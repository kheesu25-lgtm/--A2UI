"""Gemini 임베딩 기반 검색(RAG). 임베딩 실패 시 키워드 검색으로 폴백. 노트북/부품 공용."""
import csv, hashlib, json, os, re
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent.parent / "data"
LAPTOPS = json.loads((DATA / "laptops.json").read_text(encoding="utf-8"))
PARTS = json.loads((DATA / "parts.json").read_text(encoding="utf-8"))
GAMES = json.loads((DATA / "games.json").read_text(encoding="utf-8"))
GAME_BY_ID = {g["id"]: g for g in GAMES}
GAMES_CACHE = DATA / "games_cache.json"     # AI가 검색해서 찾은 게임 사양(추정). 한 번 찾으면 저장해 두고 재사용


def register_game(g):
    """게임/프로그램을 목록에 등록(이미 있으면 기존 것을 돌려줌)"""
    if g["id"] in GAME_BY_ID:
        return GAME_BY_ID[g["id"]]
    GAMES.append(g)
    GAME_BY_ID[g["id"]] = g
    return g


try:
    for _g in json.loads(GAMES_CACHE.read_text(encoding="utf-8")):
        register_game(_g)
except (OSError, ValueError):
    pass
GUIDE = json.loads((DATA / "guide.json").read_text(encoding="utf-8"))
GUIDE_BY_ID = {g["id"]: g for g in GUIDE}
LAPTOP_BY_ID = {l["id"]: l for l in LAPTOPS}
PART_BY_ID = {p["id"]: p for p in PARTS}
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")


def _parse_specs(detail):
    """'키: 값 / 키: 값 ...' -> [(키, 값)]. 값 안에 ' / '가 있으면 앞 항목에 이어 붙인다."""
    out = []
    for piece in detail.split(" / "):
        if ": " in piece:
            k, v = piece.split(": ", 1)
            out.append([k.strip(), v.strip()])
        elif out:
            out[-1][1] += " / " + piece.strip()
    return [tuple(x) for x in out]


def _load_danawa():
    """다나와 인기순 부품 TOP10 x 9개 분류(CPU·쿨러·메인보드·RAM·GPU·SSD·HDD·케이스·파워). 실제 제품 사양 자료(가격 없음)."""
    f = DATA / "danawa_parts.csv"
    if not f.exists():
        return []
    items = []
    with open(f, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            items.append({"id": f"dnw-{len(items) + 1:02d}", "category": r["카테고리"], "rank": int(r["번호"] or 0), "title": r["타이틀"],
                          "specs": _parse_specs(r["상세 정보"]), "url": r["상세페이지 URL"], "image": r["사진 URL"]})
    return items


DANAWA = _load_danawa()
DANAWA_BY_ID = {d["id"]: d for d in DANAWA}


def danawa_text(d):
    keep = [f"{k} {v}" for k, v in d["specs"] if not k.startswith("[KC") and "인증" not in k][:24]
    return f"{d['category']} {d['title']} | 다나와 인기 {d['rank']}위 | " + " | ".join(keep)


def laptop_text(l):
    return (f"{l['brand']} {l['name']} | CPU {l['cpu']} | GPU {l['gpu']} | RAM {l['ram_gb']}GB | "
            f"SSD {l['ssd_gb']}GB | {l['display']} | {l['weight_kg']}kg | 배터리 {l['battery']} | "
            f"용도 {', '.join(l['tags'])} | {l['note']}")


def guide_text(g):
    return (f"{g['title']} | {g['one_line']} | {g['role']} | "
            + " ".join(f"{a['with']} {a['effect']}" for a in g["affects"]) + f" | {g['buying']}")


def part_text(p):
    return f"{p['category']} {p['name']} | {p['spec']} | 용도 {', '.join(p['tags'])} | {p['note']}"


class Retriever:
    """search() -> [(item, score 0~1)]"""

    def __init__(self, client, items, text_fn, tag):
        self.client, self.items, self.tag = client, items, tag
        self.texts = [text_fn(i) for i in items]
        self.emb = self._load_or_build()

    def _embed(self, texts, task):
        from google.genai import types
        vecs = []
        for i in range(0, len(texts), 100):
            r = self.client.models.embed_content(
                model=EMBED_MODEL, contents=texts[i:i + 100],
                config=types.EmbedContentConfig(task_type=task))
            vecs += [e.values for e in r.embeddings]
        a = np.array(vecs, dtype="float32")
        return a / np.linalg.norm(a, axis=1, keepdims=True)

    def _load_or_build(self):
        if self.client is None:
            return None
        h = hashlib.md5(("".join(self.texts) + EMBED_MODEL).encode()).hexdigest()[:10]
        f = DATA / f"emb_{self.tag}_{h}.npy"
        if f.exists():
            return np.load(f)
        try:
            e = self._embed(self.texts, "RETRIEVAL_DOCUMENT")
            np.save(f, e)
            return e
        except Exception as ex:  # noqa
            print(f"[rag:{self.tag}] 임베딩 실패 -> 키워드 검색 사용:", ex)
            return None

    def _keyword_scores(self, q):
        toks = set(re.findall(r"[\w가-힣]+", q.lower()))
        if not toks:
            return np.zeros(len(self.items), dtype="float32")
        return np.array([sum(t in self.texts[i].lower() for t in toks) / (len(toks) + 1)
                         for i in range(len(self.items))], dtype="float32")

    def search(self, query, k=8, flt=None):
        scores = None
        if self.emb is not None:
            try:
                scores = self.emb @ self._embed([query], "RETRIEVAL_QUERY")[0]
            except Exception as ex:  # noqa
                print(f"[rag:{self.tag}] 쿼리 임베딩 실패:", ex)
        if scores is None:
            scores = self._keyword_scores(query)
        out = []
        for i in np.argsort(-scores):
            it = self.items[i]
            if flt and not flt(it):
                continue
            out.append((it, float(max(0.0, min(1.0, scores[i])))))
            if len(out) >= k:
                break
        return out
