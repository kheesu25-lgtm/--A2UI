"""노트북 견적 + PC 조립 에이전트.
Gemini는 '무엇을 할지'(intent JSON)만 정하고, 서버가 RAG 결과·호환성 검사·합계를 계산해
A2UI v1.0 메시지(createSurface/updateComponents/updateDataModel)로 화면을 만든다.
"""
import json, os, re, time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
from . import gamelookup  # noqa: E402
from . import mypc  # noqa: E402
from . import pcfit  # noqa: E402
from . import prices  # noqa: E402
from . import screens as S  # noqa: E402
from . import wizard  # noqa: E402
from .compat import CATS, CAT_LABEL, check_build, missing, parts_of, total  # noqa: E402
from .uses import USE_BY_ID, USES, merge_targets, read_answers
from . import specs
from . import register
from .rag import (DANAWA, danawa_text, GAME_BY_ID, GUIDE, GUIDE_BY_ID, LAPTOP_BY_ID, LAPTOPS, PART_BY_ID, PARTS, Retriever,  # noqa: E402
                 guide_text, laptop_text, part_text)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
# 기본 모델이 과부하(503)일 때 순서대로 시도할 대체 모델 (쉼표로 구분해 .env에서 변경 가능)
MODELS = [MODEL] + [m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.5-flash").split(",")
                    if m.strip() and m.strip() != MODEL]
KEY = os.getenv("GEMINI_API_KEY", "")
client = None
if KEY and "여기에" not in KEY:
    from google import genai
    client = genai.Client(api_key=KEY)
laptop_rag = Retriever(client, LAPTOPS, laptop_text, "laptop")
part_rag = Retriever(client, PARTS, part_text, "part")
spec_rag = Retriever(client, DANAWA, danawa_text, "danawa")      # 다나와 인기순 부품 사양 자료(RAG)
guide_rag = Retriever(client, GUIDE, guide_text, "guide")

SYSTEM = """당신은 한국어 노트북 견적/PC 조립 상담 에이전트입니다. 사용자의 말에서 의도를 파악해 JSON 하나만 출력합니다.
{
 "speech": "TTS로 읽을 1~2문장, 합쳐 80자 안팎의 짧은 구어체(마크다운/이모지 금지, 금액은 '189만 원'처럼)",
 "action": "ask_mode | ask_usage | ask_budget | recommend | build_suggest | explain | answer",
 "topic": "explain일 때만: overview(부품끼리 영향/구매 기준)|cpu|gpu|ram|ssd|display|battery(배터리·무게)|os(윈도우·맥·ARM)",
 "profile": {"mode": "laptop|build|null", "usage": ["사무/인강","대학생","영상편집","게임","코딩","3D/디자인","휴대성","가성비" 중 해당하는 것], "budget_man": 정수(만원)|null, "prefs": "무게/배터리/브랜드 등 선호 요약|null", "games": ["PC 모드에서 사용자가 말한 게임·프로그램 이름(말한 그대로, 없으면 빈 배열)"]},
 "picks": [{"id": "<노트북 후보 id>", "reason": "초보자도 이해하는 쉬운 말로, 사용자의 용도와 스펙을 연결한 이유 한 줄(예: '영상편집이라 RAM 32GB와 외장그래픽이 중요한데 둘 다 갖췄어요')"}]
}
규칙:
- profile에는 이번 대화에서 새로 알게 된 값만 채우고, 모르면 null/빈 배열. [현재 프로필]은 이미 알고 있는 값입니다.
- 모드(노트북/조립)가 불명확하면 ask_mode, 용도를 모르면 ask_usage, 예산을 모르면 ask_budget. 한 번에 하나만.
- 모드가 laptop이고 용도·예산을 알면 recommend: picks에 [노트북 후보]의 id만 2~3개(예산 이내 우선). 후보에 없는 모델·스펙·가격을 절대 만들지 마세요.
- 모드가 build이고 할 작업(게임·프로그램)과 예산을 알면 build_suggest: 부품은 고르거나 말하지 마세요. 구성·호환·가격은 서버가 규칙으로 계산해 화면에 보여줍니다. 사용자가 말한 게임·프로그램 이름만 profile.games에 담으세요.
- 사용자가 부품이 뭔지, 스펙이 무슨 뜻인지, 부품끼리 어떤 영향인지, 뭘 봐야 하는지 물으면 explain + topic. 설명 본문은 서버가 가진 가이드를 쓰니 speech에는 한 줄 소개만 하세요.
- speech는 짧게 끊어 말하세요. 추천 설명은 가장 중요한 이유 한 가지만 쉬운 말로 짚고, 자세한 내용은 화면 카드에 맡기세요. 긴 나열은 하지 말고 사용자가 이어서 말할 수 있게 두세요.
- [내 설정(참고용)]은 사용자가 저장해 둔 취향일 뿐이에요. 이번 발화에서 말하지 않은 조건을 단정하지 말고, 필요하면 '저장해 둔 설정 기준으로'라고 밝히세요.
- 일반 질문이나 잡담은 answer로 짧게 답하되, 데이터에 없는 내용은 모른다고 하세요.
- 사용자가 '더 가볍게', '배터리 중시'처럼 조건을 바꾸면 prefs를 갱신하고 다시 recommend 하세요.
"""

ACTIONS_NEEDING_LLM = {"answer", "set_budget", "set_usage", "auto_build"}

app = FastAPI()


class Turn(BaseModel):
    role: str
    text: str


class ChatReq(BaseModel):
    message: str | None = None
    action: dict | None = None   # A2UI renderer_to_agent 'action' 객체
    history: list[Turn] = []
    state: dict | None = None


NO_BUILD_NOTE = ("\n- 지금은 PC 조립을 지원하지 않습니다. mode는 항상 laptop이고 ask_mode/build_suggest는 쓰지 마세요. "
                 "조립 견적을 물으면 answer로 '조립 견적은 곧 추가될 예정이에요. 지금은 노트북 추천을 도와드릴게요'라고 안내하세요.")


def new_state():
    mode = None if S.build_enabled() else "laptop"
    return {"profile": {"mode": mode, "usage": [], "budget_man": None, "prefs": None, "titles": [], "my_pc": None, "settings": None, "use": None, "uses": None, "target": None},
            "build": {}, "cart": [], "last_quote": None, "wizard": None}


def brief(text, sentences=2, limit=120):
    """AI 답변을 짧게: 앞의 두 문장까지만. 너무 길면 한 문장만 남긴다."""
    parts = [x for x in re.split(r"(?<=[.!?])\s+", str(text or "").strip()) if x]
    out = " ".join(parts[:sentences])
    if len(out) > limit and parts:
        out = parts[0]
    return out[:limit * 2]


def pack(speech, messages, state):
    parts = parts_of(state.get("build") or {})
    summary = None
    if state.get("wizard") is not None or (parts and (state.get("profile") or {}).get("mode") == "build"):
        summary = {
            "parts": [{"category": CAT_LABEL[c], "name": parts[c]["name"],
                       "spec": parts[c]["spec"], "price": parts[c]["price_krw"],
                       **prices.cached_seller(state["build"][c])}
                      for c in CATS if c in parts],
            "total": total(state.get("build") or {}),
        }
    return {"speech": speech, "messages": messages, "state": state, "build_summary": summary}


def track(state, event, **params):
    """사용 기록(GTM) 신호를 응답에 싣는다. 입력한 글·사양은 넣지 않고 종류만 담는다."""
    state.setdefault("_track", []).append({"event": event, **params})


def guide_reply(speech, g, state):
    track(state, "part_guide_view", detail=g["id"])
    return pack(speech or g["one_line"], S.guide_topic(g), state)


def track_use_detail(state, uses, ctx):
    """작업별 세부 설정을 실제로 채웠는지: 용도 id와 방식(직접 입력/선택)만 기록"""
    filled, typed = [], False
    for uid in uses:
        pre = f"{uid}_" if any(k.startswith(f"{uid}_") for k in ctx) else ""
        keys = [(f"{pre}q{i}", f"{pre}x{i}") for i in range(len(USE_BY_ID[uid]["questions"]))]
        if any(ctx.get(q) or ctx.get(x) for q, x in keys):
            filled.append(uid)
            typed = typed or any(ctx.get(x) for _, x in keys)
    if filled:
        track(state, "use_detail", use="+".join(filled), detail="typed" if typed else "chip")


def parse_json(t):
    t = re.sub(r"^```(?:json)?|```$", "", t.strip(), flags=re.M).strip()
    return json.loads(t)


_down = {}   # 모델 -> 이 시각까지 건너뛰기


def call_llm(message, history, state, laptops, parts, specs=""):
    from google.genai import types
    cand_l = [{k: l[k] for k in ("id", "brand", "name", "cpu", "gpu", "ram_gb", "ssd_gb", "weight_kg",
                                 "battery", "price_krw", "tags", "note")} for l in laptops]
    ctx = (f"[현재 프로필]\n{json.dumps(state['profile'], ensure_ascii=False)}\n\n"
           f"[노트북 후보]\n{json.dumps(cand_l, ensure_ascii=False)}\n\n"
           f"{settings_note(state['profile'])}{specs_note(specs)}\n\n[사용자 발화]\n{message}")
    contents = [types.Content(role=t.role, parts=[types.Part(text=t.text)]) for t in history[-8:]]
    contents.append(types.Content(role="user", parts=[types.Part(text=ctx)]))
    cfg = types.GenerateContentConfig(system_instruction=SYSTEM + ("" if S.build_enabled() else NO_BUILD_NOTE),
                                      response_mime_type="application/json", temperature=0.3,
                                      http_options=types.HttpOptions(timeout=20000))
    return gen(contents, cfg, lambda r: parse_json(r.text))


def specs_note(specs):
    return ("\n\n[부품 사양 자료(다나와 인기순, 가격 없음 — 사실은 이 자료만 근거로 말하고 없는 값은 지어내지 마세요)]\n" + specs) if specs else ""


def gen(contents, cfg, parse=lambda r: r):
    """기본 모델 -> 대체 모델 순서로 한 번씩 시도. 최근 실패한 모델은 잠시 건너뛴다. (AI 호출은 모두 이 함수를 거친다)"""
    if client is None:
        raise RuntimeError("GEMINI_API_KEY 없음")
    last = None
    now = time.time()
    order = [m for m in MODELS if _down.get(m, 0) < now] or MODELS
    for model in order:
        try:
            return parse(client.models.generate_content(model=model, contents=contents, config=cfg))
        except Exception as ex:  # noqa
            last = ex
            code = getattr(ex, "code", None)
            print(f"[llm] {model} 실패: {type(ex).__name__} {code}")
            # 404(없는 모델)·하루 한도 소진은 오래, 일시적 과부하는 1분 건너뜀
            _down[model] = time.time() + (900 if code == 404 else 3600 if "PerDay" in str(ex) else 60)
    raise last


def merge_profile(state, upd):
    p = state["profile"]
    if not isinstance(upd, dict):
        return
    if upd.get("mode") in ("laptop", "build"):
        p["mode"] = upd["mode"]
    if upd.get("usage"):
        p["usage"] = [u for u in upd["usage"] if u in S.USAGES] or p["usage"]
    if isinstance(upd.get("budget_man"), (int, float)) and upd["budget_man"] > 0:
        p["budget_man"] = int(upd["budget_man"])
    if upd.get("prefs"):
        p["prefs"] = str(upd["prefs"])[:120]


TOPIC_WORDS = {   # AI 없이 부품 질문을 알아듣기 위한 키워드
    "overview": ["영향", "부품끼리", "어떤 부품", "뭘 봐야", "뭘 보고", "어떻게 골라", "고르는 법", "기준"],
    "cpu": ["cpu", "씨피유", "프로세서", "코어"], "gpu": ["그래픽", "gpu", "지포스", "rtx", "외장"],
    "ram": ["램", "ram", "메모리"], "ssd": ["ssd", "저장", "용량", "하드"],
    "display": ["화면", "디스플레이", "oled", "해상도", "주사율"], "battery": ["배터리", "무게", "가벼", "휴대"],
    "os": ["윈도우", "맥북", "macos", "운영체제", "arm"],
}
ASK_WORDS = ["뭐", "뭔", "무슨", "설명", "차이", "알려", "어떤", "왜", "의미", "?"]


def guess_topic(message):
    m = message.lower()
    if not any(w in m for w in ASK_WORDS):
        return None
    for tid, words in TOPIC_WORDS.items():
        if any(w in m for w in words):
            return tid
    return None


USAGE_KW = {"영상편집": ["영상", "편집", "유튜브", "프리미어"], "게임": ["게임", "롤", "배그"], "코딩": ["코딩", "개발", "프로그래밍"],
            "대학생": ["대학생", "학교", "수업", "과제"], "사무/인강": ["사무", "인강", "문서", "업무", "회사"],
            "3D/디자인": ["3d", "디자인", "렌더", "캐드"], "휴대성": ["휴대", "들고"], "가성비": ["가성비", "저렴", "싼"]}


def apply_quick(state, message):
    """말한 내용에서 용도·예산을 규칙으로 먼저 읽어 프로필에 반영한다. 새로 말한 값이 이전 값보다 우선이고,
    용도가 바뀌면 이전 선호(가벼움 등)는 초기화한다. (AI를 못 쓸 때도, 후보를 고를 때도 쓰인다)"""
    p, m = state["profile"], message.lower()
    use = [u for u, ws in USAGE_KW.items() if any(w in m for w in ws)]
    if use:
        p["usage"] = [u for u in S.USAGES if u in use]
        p["prefs"] = None
    b = re.findall(r"(\d+(?:\.\d+)?)\s*만\s*원?", m)
    if b:
        p["budget_man"] = max(10, min(2000, int(float(b[-1]))))
    if "가벼" in m:
        p["prefs"] = S.PREF_TEXT["가벼운 게 중요해요"]
    elif "배터리" in m and ("오래" in m or "중시" in m or "중요" in m):
        p["prefs"] = S.PREF_TEXT["배터리가 중요해요"]
    # 노트북 / 내 용도에 맞는 PC 모드 판별, 말한 게임·AI(DB에 있는 것)
    if any(w in m for w in ("노트북", "랩탑")):
        p["mode"] = "laptop"
    elif any(w in m for w in ("조립", "데스크탑", "본체", "컴퓨터", "pc", "피씨")):
        p["mode"] = "build"
    t = parse_target(message)
    if t:
        p["target"] = {**(p.get("target") or {}), **t}
    ids = pcfit.guess_titles(message)
    if ids:
        p["titles"] = list(dict.fromkeys((p.get("titles") or []) + ids))
        p["mode"] = p["mode"] or "build"


def parse_target(message):
    """말한 목표 해상도·FPS·무거운 작업 -> {res, fps, heavy} (말한 것만)"""
    m, t = message.lower(), {}
    if re.search(r"4k|uhd|2160", m):
        t["res"] = "4K"
    elif re.search(r"qhd|1440|2k|투케이", m):
        t["res"] = "QHD"
    elif re.search(r"fhd|1080|풀\s?hd|풀에이치디", m):
        t["res"] = "FHD"
    f = re.search(r"(\d{2,3})\s*(?:fps|프레임|hz|헤르츠)", m)
    if f and 30 <= int(f.group(1)) <= 360:
        t["fps"] = int(f.group(1))
    if any(w in m for w in ("큰 씬", "큰씬", "대규모", "복잡", "무거운", "대용량", "합성", "렌더링 위주", "동시")):
        t["heavy"] = True
    return t


def resolve_names(names, notes):
    """직접 입력한 게임·프로그램 이름 -> id. DB에 없으면 AI가 검색해서 사양을 찾아 온다(최대 3개)."""
    ids = []
    for n in [str(x) for x in names if str(x).strip()][:3]:
        st, g = gamelookup.lookup(n, gen)
        if g:
            ids.append(g["id"])
            if st == "ai":
                notes.append(f"‘{g['name']}’ 사양은 AI가 검색해서 찾은 추정값이에요. 공식 사양과 다를 수 있어요.")
        elif st == "notfound":
            notes.append(f"‘{n}’의 요구 사양을 찾지 못했어요. 이름을 다시 확인해 주세요.")
        elif st == "error":
            notes.append(f"‘{n}’를 지금은 찾아올 수 없어요(AI 사용 한도나 연결 문제). 잠시 후 다시 시도해 주세요.")
    return ids


def conditions_card(p, note=None):
    return S.ask_build_conditions(p, note) if (p.get("mode") == "build" and S.build_enabled()) else S.ask_conditions(p, note)


def build_flow(state, speech="", notes=None):
    """내 게임·AI에 맞는 PC 구성(규칙 기반 탐색) + 각각 어느 정도 돌아가는지. AI가 없어도 동작한다."""
    p = state["profile"]
    note = " ".join(notes or []) or None
    if not p.get("titles") and p.get("use") in USE_BY_ID:          # 프로그램을 안 골랐으면 용도의 일반 기준으로
        p["titles"] = [USE_BY_ID[p["use"]]["generic"]]
        note = ((note + " ") if note else "") + "프로그램을 고르지 않아 ‘일반 기준’(추정)으로 맞췄어요."
    if not p.get("titles"):
        return pack(speech or "어떤 작업을 할 PC인지 알려 주세요.", S.ask_build_conditions(p, note), state)
    if not p.get("budget_man"):
        return pack(speech or "예산은 어느 정도로 생각하세요?", S.ask_build_conditions(p, note), state)
    state["build"], ok = pcfit.suggest_build(p["titles"], p["budget_man"] * 10000, p.get("target"))
    if not state["build"]:
        return pack("구성을 만들지 못했어요.", S.error_view("조건에 맞는 호환 구성을 찾지 못했어요."), state)
    msg = speech or "고른 작업에 맞춰 PC를 맞췄어요. 각각 어느 정도 돌아가는지도 함께 보여드릴게요."
    if not ok:
        note = ((note + " ") if note else "") + "예산 안에서는 모두 돌리기 어려워서 가장 가까운 구성을 보여드려요."
    return pack(msg, S.build_view(state["build"], p, note), state)


def fallback_reply(message, state, query, budget):
    """AI를 못 쓸 때: 부품 질문은 키워드로, 추천은 RAG 검색 + 적합도 점수로, 나머지는 입력 카드로."""
    p = state["profile"]
    if not S.build_enabled():
        p["mode"] = "laptop"
    tid = guess_topic(message)
    if tid:
        g = GUIDE_BY_ID[tid]
        return guide_reply("", g, state)
    if p["mode"] == "build" and S.build_enabled():
        return build_flow(state)
    if p["mode"] is None and not (p["usage"] and p["budget_man"]):
        return pack("노트북 추천과 내 용도에 맞는 PC 중 어느 쪽이 좋으세요?", S.welcome(), state)
    p["mode"] = p["mode"] or "laptop"
    if p["usage"] and p["budget_man"]:
        hits = laptop_rag.search(query, k=20, flt=(lambda l: l["price_krw"] <= budget * 1.1) if budget else None)
        score_of = {l["id"]: sc for l, sc in hits}
        ranked = sorted((l for l, _ in hits), key=lambda l: (-S.fit(l, p)["score"], l["price_krw"]))[:3]
        if not ranked:
            return pack("조건에 맞는 노트북을 찾지 못했어요. 예산이나 용도를 바꿔볼까요?",
                        S.no_result(p, "이 예산과 조건에서 추천할 수 있는 모델이 데이터에 없어요."), state)
        picks = []
        for l in ranked:
            f = S.fit(l, p)
            why = (" · ".join(x.replace(" 충분", "") for x in f["strengths"]) + "이(가) 내 용도에 충분해요") if f["strengths"] \
                else "예산 안에서 균형이 좋은 편이에요"
            picks.append((l, why, score_of.get(l["id"], 0.0)))
        track(state, "laptop_recommend", detail="basic")
        return pack("AI 사용 한도가 소진돼서 간단 모드로 골랐어요. 적합도 점수 순으로 보여드릴게요.", S.recommend(picks, p), state)
    return pack("지금은 AI 답변을 쓸 수 없어요. 용도와 예산을 고르면 바로 추천해 드릴게요.",
                S.ask_conditions(p, "AI 사용 한도가 소진돼 간단 모드예요. 조건을 고르면 추천해 드려요."), state)


COMPARE_RE = re.compile(r"(내|지금|현재|쓰던|쓰는)\s*(pc|피씨|컴퓨터|컴|본체|데스크탑)?.*(맞춘|추천한|견적|새|조립).*(비교|차이|견줘|뭐가\s*달라)|(맞춘|추천한|견적).*(내|지금|현재).*(비교|차이)|(비교|차이).*(내|지금|현재)\s*(pc|피씨|컴퓨터|본체)", re.I)


def compare_pcs(state):
    """'내 PC랑 맞춘 PC 비교해줘'처럼 말했을 때만 나오는 비교 화면"""
    p = state["profile"]
    if not state.get("build"):
        return pack("비교할 맞춘 PC가 아직 없어요. 먼저 PC를 맞춰 볼까요?",
                    S.text_only("비교할 맞춘 PC가 아직 없어요. ‘내 용도에 맞는 PC’로 먼저 견적을 만들어 주세요."), state)
    if not p.get("my_pc") or p["my_pc"].get("kind") == "manual-empty":
        return pack("비교하려면 내 PC 사양이 필요해요.", S.my_pc_empty(), state)
    track(state, "my_pc_compare", detail="build_vs_mine")
    return pack("내 PC와 맞춘 PC를 비교해 봤어요.", S.compare_view(state["build"], p), state)


def register_my_pc(message, req, state):
    """'내 컴퓨터에 등록해줘' -> 말한 부품/모델명(이번 말 또는 앞선 말)으로 사양을 찾아 바로 저장한다."""
    p = state["profile"]
    past = [t.text for t in reversed(req.history or []) if t.role == "user"][:6]
    my = register.from_parts(message)
    name = register.model_name([message] + past)
    status = "ok"
    if not my and not name:                       # 모델명이 없으면 앞선 말의 부품 이름이라도 사용
        my = next((m for m in (register.from_parts(t) for t in past) if m), None)
    if not my and name:
        my = register.from_catalog(name)
        if not my:
            my, status = register.from_search(name, gen) if client else (None, "error")
    if my:
        p["my_pc"] = my
        msg = f"{my['name']} 사양을 저장했어요. 아래에서 맞는지 확인해 주세요."
        return pack(msg, S.my_pc_saved(my), state) | {"save_my_pc": my}
    if not name:
        msg = "어떤 컴퓨터인지 모델명이나 CPU·그래픽카드를 알려 주세요."
    elif status == "notfound":
        msg = f"‘{name}’ 사양을 확실히 찾지 못했어요. CPU와 그래픽카드를 알려 주시면 저장할게요."
    else:
        msg = f"지금은 ‘{name}’ 사양을 검색할 수 없어요. CPU와 그래픽카드를 알려 주시면 저장할게요."
    return pack(msg, S.text_only("예) “i7-13700H, RTX 4050, 램 16GB 내 컴퓨터에 등록해줘”"), state)


def handle_llm(message, req, state):
    if register.INTENT.search(message):
        return register_my_pc(message, req, state)
    if COMPARE_RE.search(message):                  # 비교 요청(내 PC vs 맞춘 PC): 요청했을 때만 보여 준다
        return compare_pcs(state)
    hits = specs.find_by_model(message) if specs.is_ask(message) else []
    if hits:                                       # 모델명을 말하며 물으면 사양 자료에서 바로 찾아 보여 준다
        track(state, "part_spec_view", detail=str(hits[0].get("category") or "unknown"))
        return pack("사양을 찾았어요. 아래 카드를 확인해 보세요.", S.spec_cards(hits), state)
    if client is None:
        return pack("API 키가 설정되지 않았어요.", S.error_view(".env 파일에 GEMINI_API_KEY를 설정하고 서버를 다시 시작해 주세요."), state)
    p = state["profile"]
    apply_quick(state, message)
    if p.get("use") in USE_BY_ID and p.get("mode") == "build" and S.build_enabled():
        track(state, "use_detail", use=p["use"], detail="chat")
        return use_answer(state, message)
    q = " ".join([message, " ".join(p["usage"]), p["prefs"] or "", p["mode"] or ""])
    budget = (p["budget_man"] or 0) * 10000
    in_budget = (lambda l: l["price_krw"] <= budget * 1.1) if budget else None
    lap_hits = laptop_rag.search(q, k=8, flt=in_budget)
    laptops = [l for l, _ in lap_hits]
    if p["usage"]:                                  # 검색 후보 + 내 용도 적합도가 높은 노트북을 함께 후보로
        pool = [l for l in LAPTOPS if not in_budget or in_budget(l)]
        for l in sorted(pool, key=lambda l: -S.fit(l, p)["score"])[:6]:
            if all(l["id"] != x["id"] for x in laptops):
                laptops.append(l)
    score_of = {l["id"]: sc for l, sc in lap_hits}
    parts = []                                 # PC 구성은 서버가 규칙으로 탐색하므로 AI에 부품 후보를 보내지 않는다
    try:
        extra = {}
        if specs.has_part_words(message):                # 부품 질문이면 사양 자료에서 비슷한 제품을 찾아 AI 답변의 근거로 준다
            try:
                extra["specs"] = specs.context_text([d for d, sc in spec_rag.search(message, k=3) if sc > 0.2])
            except Exception as ex:  # noqa
                print("[specs] 검색 실패:", ex)
        d = call_llm(message, req.history, state, laptops, parts, **({"specs": extra["specs"]} if extra.get("specs") else {}))
    except Exception as ex:  # noqa   # AI가 막혀도(한도 소진·과부하) 응답이 비지 않게 규칙 기반으로 대신 답한다
        print(f"[fallback] AI 없이 응답: {type(ex).__name__} {getattr(ex, 'code', None)}")
        return fallback_reply(message, state, q, budget)
    merge_profile(state, d.get("profile"))
    speech = brief(d.get("speech", ""))
    act = d.get("action", "answer")
    if not S.build_enabled():              # 조립 모드는 이후 업데이트: 항상 노트북 흐름
        p["mode"] = "laptop"
        if act == "build_suggest":
            act = "answer"
            speech = "조립 견적은 곧 추가될 예정이에요. 지금은 노트북 추천을 도와드릴게요."
        elif act == "ask_mode":
            act = "ask_usage"
    notes = []
    if p["mode"] == "build" and S.build_enabled():
        names = (d.get("profile") or {}).get("games") if isinstance(d.get("profile"), dict) else None
        if isinstance(names, list) and names:      # 말한 게임·프로그램 중 DB에 없는 것은 AI가 검색해서 찾아 온다
            p["titles"] = list(dict.fromkeys((p.get("titles") or []) + resolve_names(names, notes)))
        if act in ("recommend", "build_suggest", "ask_usage", "ask_budget", "ask_mode", "answer") and (p.get("titles") or act != "answer"):
            return build_flow(state, speech, notes)
    if act == "explain":
        g = GUIDE_BY_ID.get(d.get("topic"))
        if g is None:
            hit = guide_rag.search(message, k=1)
            g = hit[0][0] if hit else GUIDE_BY_ID["overview"]
        return guide_reply(speech, g, state)
    # 서버 보정: 필요한 정보가 비었으면 추천 대신 되묻는다
    if act in ("recommend", "build_suggest"):
        act = ("ask_mode" if not p["mode"] else "ask_usage" if not p["usage"]
               else "ask_budget" if not p["budget_man"] else
               ("recommend" if p["mode"] == "laptop" else "build_suggest"))
    if act == "ask_mode":
        return pack(speech or "노트북 추천과 내 용도에 맞는 PC 중 어느 쪽이 좋으세요?", S.welcome(), state)
    if act in ("ask_usage", "ask_budget"):
        return pack(speech or "용도와 예산을 한 번에 알려 주세요.", S.ask_conditions(p), state)
    if act == "recommend":
        picks = [(LAPTOP_BY_ID[x["id"]], str(x.get("reason", "")), score_of.get(x["id"], 0.0))
                 for x in d.get("picks", []) if isinstance(x, dict) and x.get("id") in LAPTOP_BY_ID][:3]
        if budget:
            picks = [t for t in picks if t[0]["price_krw"] <= budget * 1.1]
        if not picks:
            return pack("조건에 맞는 노트북을 찾지 못했어요. 예산이나 용도를 바꿔볼까요?",
                        S.no_result(p, "이 예산과 조건에서 추천할 수 있는 모델이 데이터에 없어요."), state)
        track(state, "laptop_recommend", detail="ai")
        return pack(speech, S.recommend(picks, p), state)
    return pack(speech or "네, 말씀해 주세요.", S.text_only(speech or "네, 말씀해 주세요."), state)


def use_answer(state, message):
    """용도별 질문에 대한 채팅 답: 이미 아는 프로그램은 바로, 모르는 이름은 AI가 사양을 찾아 반영하고 PC를 맞춘다."""
    p, notes = state["profile"], []
    known = [i for i in p.get("titles") or [] if i in GAME_BY_ID and not GAME_BY_ID[i].get("generic")]
    if not known:
        words = [w.strip() for w in re.split(r"[,，/·\n]|\s{2,}|\s(?:랑|이랑|하고|와|과)\s", re.sub(r"\d+\s*만\s*원?", " ", message)) if w.strip()]
        names = [w for w in words if not parse_target(w) and len(w) >= 2][:3]
        if names and client is not None:
            known = resolve_names(names, notes)
        p["titles"] = known
    if not p.get("budget_man"):
        return pack("예산은 어느 정도로 생각하세요?", S.ask_build_conditions(p, " ".join(notes) or None), state)
    return build_flow(state, "", notes)


def laptop_quote(state):
    l = LAPTOP_BY_ID[state["cart"][0]]
    items = [{"label": f"{l['brand']} {l['name']}", "amount": l["price_krw"]}]
    return S.quote(items, l["price_krw"], "laptop", state["profile"])


def _clean_name(x, n=20):
    return re.sub(r"[\x00-\x1f]", " ", str(x)).strip()[:n]


def remember(state, **patch):
    """내 설정을 갱신한다. 저장은 브라우저가 하므로, 응답에 '저장하라'는 신호를 실어 보낸다."""
    p = state["profile"]
    st = dict(p.get("settings") or {})
    st.update(patch)
    p["settings"] = st
    state["_save_settings"] = st


def collect_settings(ctx, state):
    """설정 화면 입력 -> 검증된 설정. 직접 입력한 게임은 AI가 검색해 오고, 모르는 값·형식은 버린다."""
    notes = []
    old = (state["profile"].get("settings") or {})

    def lst(k):
        v = ctx.get(k)
        return v if isinstance(v, list) else []
    has_uses = isinstance(ctx.get("uses"), list)                   # 2단계 화면에서 온 저장이면 고른 작업만 남긴다
    uses = [u for u in lst("uses") if u in USE_BY_ID]
    ids = [i for i in lst("games") if isinstance(i, str) and i in GAME_BY_ID and GAME_BY_ID[i]["kind"] in ("game", "program")]
    ids += resolve_names(lst("extra"), notes)
    ids = [i for i in dict.fromkeys(ids) if GAME_BY_ID[i]["kind"] in ("game", "program") and not GAME_BY_ID[i].get("generic")]
    programs = {}
    for u in uses:
        if u in ("game", "ai"):
            continue
        pids = [i for i in lst("keep_" + u) if isinstance(i, str) and i in GAME_BY_ID and GAME_BY_ID[i]["kind"] == "program"]
        pids += resolve_names(lst("extra_" + u), notes)
        pids = [i for i in dict.fromkeys(pids) if i in GAME_BY_ID and not GAME_BY_ID[i].get("generic")]
        if pids:
            programs[u] = [{"id": i, "name": GAME_BY_ID[i]["name"]} for i in pids]
    if has_uses and "game" not in uses:
        ids = []
    web = [w for w in (_clean_name(x) for x in lst("webai") + lst("webextra")) if w]
    local = [i for i in dict.fromkeys(lst("localai")) if isinstance(i, str) and i in GAME_BY_ID and GAME_BY_ID[i]["kind"] == "ai" and not GAME_BY_ID[i].get("generic")]
    if has_uses and "ai" not in uses:
        local = []
    try:
        budget = max(10, min(2000, int(float(ctx.get("budget")))))
    except (TypeError, ValueError):
        budget = old.get("budget_man")
    pref = lst("pref")[0] if lst("pref") else None
    return {"games": [{"id": i, "name": GAME_BY_ID[i]["name"]} for i in ids], "web_ai": list(dict.fromkeys(web))[:10],
            "local_ai": local, "budget_man": budget, "pref": pref if pref in S.PREF_TEXT else None,
            **({"uses": uses, "programs": programs} if has_uses else {})}, notes


def settings_note(profile):
    """AI에게 줄 참고용 요약(저장된 내 설정). 말하지 않은 조건을 단정하는 데 쓰지 않는다."""
    st = profile.get("settings") or {}
    parts = []
    if st.get("uses"):
        parts.append("주로 하는 작업: " + ", ".join(USE_BY_ID[u]["label"] for u in st["uses"] if u in USE_BY_ID))
    for u, lst_ in (st.get("programs") or {}).items():
        if u in USE_BY_ID and lst_:
            parts.append(f"{USE_BY_ID[u]['label']} 프로그램: " + ", ".join(x["name"] for x in lst_))
    if st.get("games"):
        parts.append("즐기는 게임: " + ", ".join(g["name"] for g in st["games"]))
    if st.get("web_ai"):
        parts.append("쓰는 AI 서비스(웹): " + ", ".join(st["web_ai"]))
    if st.get("local_ai"):
        parts.append("내 PC에서 돌리는 AI: " + ", ".join(GAME_BY_ID[i]["name"] for i in st["local_ai"] if i in GAME_BY_ID))
    return ("\n\n[내 설정(참고용)]\n" + "\n".join(parts)) if parts else ""


def wizard_show(state, note=None):
    """부품별 선택의 현재 단계 화면"""
    step = state["wizard"]["step"]
    label = CAT_LABEL[CATS[step]]
    return pack(f"부품을 하나씩 골라요. 지금은 {label} 차례예요. ({step + 1}/{len(CATS)})",
                S.wizard_view(state["build"], state["profile"], step, note), state)


def apply_use_answers(uses, ctx, state):
    """고른 작업(여러 개)의 세부 답을 읽어 게임·프로그램 id와 목표를 정한다. 아무것도 안 고른 작업은 일반 기준을 쓴다."""
    p, notes, ids, targets = state["profile"], [], [], []
    for uid in uses:
        pre = f"{uid}_" if f"{uid}_q0" in ctx else ""
        got, names, tg = read_answers(uid, ctx, pre)
        got = [i for i in got if i in GAME_BY_ID]
        if names:
            got += resolve_names(names, notes)
        ids += got or [USE_BY_ID[uid]["generic"]]
        targets.append(tg)
    if p.get("use") not in uses:                      # 용도가 바뀌면 이전 목표는 초기화
        p["target"] = None
    p["use"], p["uses"] = uses[0], uses
    track_use_detail(state, uses, ctx)
    merged = merge_targets(targets)
    if merged:
        p["target"] = merged
    return list(dict.fromkeys(ids)), notes


def collect_pc_inputs(ctx, state):
    """PC 모드 입력 카드 -> (게임·AI id 목록, 안내 문구). 직접 입력한 이름은 AI가 검색해 오고, 내 PC 입력이 있으면 저장 대상이 된다."""
    p, notes = state["profile"], []
    ids = list(p.get("titles") or []) if ctx.get("reuse") else []
    if not ctx.get("reuse"):
        for k in ("games", "ai"):
            v = ctx.get(k)
            ids += [i for i in (v if isinstance(v, list) else []) if i in GAME_BY_ID]
        extra = ctx.get("extra")
        ids += resolve_names(extra if isinstance(extra, list) else [], notes)
    ids = list(dict.fromkeys(ids))
    uses = [u for u in (ctx.get("use") if isinstance(ctx.get("use"), list) else [ctx.get("use")]) if u in USE_BY_ID]
    if uses and not ctx.get("reuse"):
        ids_u, notes_u = apply_use_answers(uses, ctx, state)       # 고른 작업들의 세부 답 -> 게임·프로그램, 목표(해상도·FPS)
        ids = list(dict.fromkeys(ids + ids_u))
        notes += notes_u
    elif uses:
        p["use"], p["uses"] = uses[0], uses
    if not ids and p.get("use") in USE_BY_ID:         # 프로그램을 안 골랐으면 용도의 '일반 기준'
        ids = [USE_BY_ID[u]["generic"] for u in (p.get("uses") or [p["use"]]) if u in USE_BY_ID]
    try:
        p["budget_man"] = max(10, min(2000, int(float(ctx.get("budget")))))
    except (TypeError, ValueError):
        pass
    cpu, gpu = str(ctx.get("cpu") or "").strip(), str(ctx.get("gpu") or "").strip()
    if cpu or gpu:                                   # 내 컴퓨터 입력: 규칙 -> AI -> 가정 순으로 읽는다
        ram = ctx.get("ram")
        ram = ram[0] if isinstance(ram, list) and ram else ram
        prev = p.get("my_pc") or {}
        p["my_pc"] = mypc.parse_my_pc(cpu, gpu, ram, gen if client else None)
        ctx["_saved"] = True
        # 저장해 둔 사양이 입력칸에 채워진 채 그대로 온 경우는 새 등록으로 세지 않는다
        state["_same_pc"] = all(str(prev.get(k)) == str(p["my_pc"][k]) for k in ("cpu_text", "gpu_text", "ram"))
        notes += p["my_pc"]["notes"]
    save = ctx.get("save")
    ids_real = [i for i in ids if not GAME_BY_ID[i].get("generic")]
    if ids_real and isinstance(save, list) and "save" in save:       # '이 선택을 내 설정으로 저장'
        remember(state, games=[{"id": i, "name": GAME_BY_ID[i]["name"]} for i in ids_real if GAME_BY_ID[i]["kind"] in ("game", "program")],
                 local_ai=[i for i in ids_real if GAME_BY_ID[i]["kind"] == "ai"], budget_man=p.get("budget_man"))
        notes.append("이 선택을 내 설정으로 저장했어요.")
    return ids, notes


def mark_purchased(state):
    """견적서의 노트북/PC를 '내 컴퓨터'로 자동 저장(저장은 브라우저가 한다)"""
    p, kind = state["profile"], state.get("last_quote")
    if kind == "laptop" and state.get("cart") and state["cart"][0] in LAPTOP_BY_ID:
        my = mypc.from_laptop(LAPTOP_BY_ID[state["cart"][0]])
    elif kind == "build" and state.get("build"):
        my = mypc.from_build(state["build"])
    else:
        return pack("저장할 견적이 아직 없어요. 견적서를 먼저 만들어 주세요.", S.text_only("저장할 견적이 아직 없어요. 견적서를 먼저 만들어 주세요."), state)
    p["my_pc"] = my
    return pack("구매를 축하해요! 이 사양을 내 컴퓨터로 저장했어요.", S.my_pc_saved(my), state) | {"save_my_pc": my}


def handle_action(req, state):
    a = req.action
    name, ctx = a.get("name"), a.get("context") or {}
    p = state["profile"]
    if name == "restart":
        s = new_state()
        s["profile"]["my_pc"] = p.get("my_pc")        # 처음으로 돌아가도 저장된 내 컴퓨터·내 설정은 유지
        s["profile"]["settings"] = p.get("settings")
        return pack("처음부터 시작할게요. 무엇을 도와드릴까요?", S.welcome(), s), None
    if name == "set_mode" and ctx.get("mode") in ("laptop", "build"):
        p["mode"] = ctx["mode"] if S.build_enabled() else "laptop"
        state["build"], state["cart"] = {}, []
        return pack("용도와 예산을 한 번에 알려 주세요." if p["mode"] == "laptop"
                    else "어떤 작업을 할 PC인지 고르고 예산을 알려 주세요.", conditions_card(p), state), None
    if name in ("ask_usage", "ask_budget", "ask_build_conditions"):          # 조건 변경도 한 장의 입력 카드로
        if name == "ask_build_conditions":
            p["mode"] = "build"
        return pack("조건을 다시 골라 주세요.", conditions_card(p), state), None
    if name == "start_wizard":                       # PC를 부품별로 하나씩 고르기
        if not S.build_enabled():
            return pack("지금은 노트북 추천만 지원해요.", S.welcome(), state), None
        p["mode"] = "build"
        ids, notes = collect_pc_inputs(ctx, state)
        track(state, "wizard_start")
        p["titles"] = ids
        state["build"], state["wizard"] = {}, {"step": 0}
        if not ids:
            notes.append("게임·AI를 고르지 않아서 호환 여부 위주로 보여드려요.")
        out = wizard_show(state, " ".join(notes) or None)
        if ctx.get("_saved"):
            out["save_my_pc"] = p["my_pc"]
        return out, None
    if name in ("wizard_pick", "wizard_back", "wizard_goto", "wizard_auto"):
        step = (state.get("wizard") or {}).get("step")
        if not isinstance(step, int) or not 0 <= step < len(CATS):
            return pack("부품을 고르는 중이 아니에요.", S.text_only("부품을 고르는 중이 아니에요. ‘부품별로 직접 고르기’로 시작해 주세요."), state), None
        if name == "wizard_pick":
            b, err = wizard.apply_choice(state["build"], step, ctx.get("id"))
            if err:
                return wizard_show(state, err), None
            state["build"] = b
            state["wizard"] = {"step": step + 1}
            if step + 1 >= len(CATS):
                state["wizard"] = None
                return pack("모든 부품을 골랐어요. 견적을 확인해 보세요.", S.build_view(state["build"], p, "부품을 하나씩 골라 완성한 구성이에요."), state), None
            return wizard_show(state), None
        if name == "wizard_back":
            new = max(0, step - 1)
        elif name == "wizard_goto":
            try:
                new = int(ctx.get("step"))
            except (TypeError, ValueError):
                new = step
            new = min(max(0, new), step)
        else:                                          # wizard_auto: 남은 단계를 추천 순서로 채우기
            b, s_next, why = wizard.auto_fill(state["build"], step, p)
            state["build"] = b
            if s_next >= len(CATS):
                state["wizard"] = None
                return pack("나머지는 추천으로 채웠어요. 견적을 확인해 보세요.", S.build_view(b, p, "나머지는 추천으로 채운 구성이에요."), state), None
            state["wizard"] = {"step": s_next}
            return wizard_show(state, why), None
        state["build"] = wizard.truncate(state["build"], new)
        state["wizard"] = {"step": new}
        return wizard_show(state, "앞 부품을 바꾸면 뒤 부품도 다시 호환을 확인해요." if name == "wizard_goto" and new < step else None), None
    if name == "use_submit":                          # 용도별 질문 카드(선택 + 직접 입력) 제출
        if not S.build_enabled():
            return pack("지금은 노트북 추천만 지원해요.", S.welcome(), state), None
        uid = ctx.get("use")
        uid = uid[0] if isinstance(uid, list) and uid else uid
        if uid not in USE_BY_ID:
            return pack("먼저 어떤 작업을 할 PC인지 골라 주세요.", S.ask_build_conditions(p, "먼저 ‘어떤 작업을 할 PC인가요?’에서 하나를 골라 주세요."), state), None
        p["mode"], p["use"] = "build", uid
        ids, names, target = read_answers(uid, ctx)
        track_use_detail(state, [uid], ctx)
        notes = []
        ids = [i for i in ids if i in GAME_BY_ID]
        if names:
            ids += resolve_names(names, notes)
        p["titles"] = list(dict.fromkeys(ids))
        p["target"] = target or None
        state["build"] = {}
        if not p.get("budget_man"):
            return pack("예산은 어느 정도로 생각하세요?", S.ask_build_conditions(p, " ".join(notes) or None), state), None
        out = build_flow(state, "", notes)
        out["open_build_summary"] = bool((out.get("build_summary") or {}).get("parts"))
        return out, None
    if name in ("pick_use", "use_generic"):          # PC 용도별 질문: 용도 선택 -> 세부 질문(채팅) / 일반 기준으로 바로
        if not S.build_enabled():
            return pack("지금은 노트북 추천만 지원해요.", S.welcome(), state), None
        p["mode"] = "build"
        uid = ctx.get("use")
        uid = uid[0] if isinstance(uid, list) and uid else uid
        uid = uid if uid in USE_BY_ID else (p.get("use") if name == "use_generic" and not ctx.get("use") else None)
        if uid is None:
            return pack("먼저 어떤 작업을 할 PC인지 골라 주세요.", S.ask_build_conditions(p, "먼저 ‘어떤 작업을 할 PC인가요?’에서 하나를 골라 주세요."), state), None
        ids, notes = collect_pc_inputs({k: v for k, v in ctx.items() if k != "use"} | {"use": [uid]}, state)
        res_extra = {"save_my_pc": p["my_pc"]} if ctx.get("_saved") else {}
        state["build"] = {}
        if name == "pick_use":
            p["use"], p["titles"], p["target"] = uid, [], None
            u = USE_BY_ID[uid]
            return pack(f"{u['label']} 작업이군요. 아래에서 고르거나 직접 적어 주세요. 채팅창에 적어도 돼요.",
                        S.use_question_view(uid, p, " ".join(notes) or None), state) | res_extra, None
        p["use"], p["titles"] = uid, []
        return build_flow(state, "", notes) | res_extra, None
    if name in ("set_build_conditions", "check_my_pc"):
        if not S.build_enabled():
            return pack("지금은 노트북 추천만 지원해요.", S.welcome(), state), None
        p["mode"] = "build"
        ids, notes = collect_pc_inputs(ctx, state)
        res_extra = {"save_my_pc": p["my_pc"]} if ctx.get("_saved") else {}
        if not ids:
            return pack("게임이나 AI를 하나 이상 골라 주세요.", S.ask_build_conditions(p, " ".join(["게임이나 AI를 하나 이상 골라 주세요."] + notes)), state) | res_extra, None
        p["titles"] = ids
        if name == "check_my_pc":
            if not p.get("my_pc"):
                return pack("내 컴퓨터 사양이 필요해요.", S.ask_build_conditions(p, " ".join(["‘3. 내 컴퓨터’에 CPU·그래픽카드를 입력해 주세요."] + notes)), state) | res_extra, None
            track(state, "my_pc_compare", detail="run_check")
            return pack("내 PC로 돌아가는지 확인해 봤어요.", S.my_pc_view(p, ids, " ".join(notes) or None), state) | res_extra, None
        out = build_flow(state, "", notes)
        out["open_build_summary"] = bool((out.get("build_summary") or {}).get("parts"))
        return out | res_extra, None
    if name in {"price_compare", "price_example"}:
        if not state.get("build"):
            return pack("비교할 PC 구성이 아직 없어요.", S.text_only("비교할 PC 구성이 아직 없어요. 먼저 PC를 맞춰 주세요."), state), None
        if name == "price_example":
            track(state, "price_compare", detail="example")
            return pack("예시 가격으로 비교 화면을 보여드릴게요.", S.price_example_view(state["build"]), state), None
        if not prices.has_key():
            return pack("실제 가격 비교에는 쇼핑 API 키가 필요해요.", S.price_setup_view(), state), None
        res = prices.compare_build(state["build"])
        track(state, "price_compare", detail="live" if res["found"] else "not_found")
        n = f"{res['found']}/{res['count']}개 부품의 최저가를 찾았어요." if res["found"] else "최저가를 찾지 못했어요."
        return pack(n + (" 합계는 화면에서 확인하세요." if res["found"] else ""), S.price_view(state["build"], res), state), None
    if name == "show_settings":
        return pack("내 설정이에요. 한 번 저장해 두면 다음부터 자동으로 채워 드려요.", S.settings_view(p), state), None
    if name == "settings_details":
        uses = ctx.get("uses")
        uses = [u for u in (uses if isinstance(uses, list) else []) if u in USE_BY_ID]
        return pack("고른 작업의 세부 내용을 알려 주세요." if uses else "고른 작업이 없어요. 기본값만 저장해도 돼요.",
                    S.settings_details_view(p, uses), state), None
    if name == "save_settings":
        st, notes = collect_settings(ctx, state)
        p["settings"] = st
        track(state, "settings_save")
        out = pack("내 설정을 저장했어요. 다음부터 조건 입력에 자동으로 채워 드려요.",
                   S.settings_details_view(p, S._saved_uses(st), " ".join(["내 설정을 저장했어요. 이 브라우저에만 저장돼요."] + notes)), state)
        out["save_settings"] = st
        return out, None
    if name == "clear_settings":
        p["settings"] = None
        return pack("저장된 내 설정을 지웠어요.", S.settings_view(p, "저장된 내 설정을 지웠어요."), state) | {"clear_settings": True}, None
    if name == "show_my_pc":
        return (pack("저장된 내 컴퓨터예요.", S.my_pc_show(p["my_pc"]), state) if p.get("my_pc")
                else pack("저장된 내 컴퓨터가 없어요.", S.my_pc_empty(), state)), None
    if name == "clear_my_pc":
        p["my_pc"] = None
        return pack("저장된 내 컴퓨터를 지웠어요.", S.my_pc_empty(), state) | {"clear_my_pc": True}, None
    if name == "mark_purchased":
        return mark_purchased(state), None
    if name == "set_conditions":
        us = ctx.get("usage")
        p["usage"] = [u for u in (us if isinstance(us, list) else []) if u in S.USAGES]
        try:
            p["budget_man"] = max(10, min(2000, int(float(ctx.get("budget")))))
        except (TypeError, ValueError):
            p["budget_man"] = None
        pref = ctx.get("pref")
        pref = pref[0] if isinstance(pref, list) and pref else None
        p["prefs"] = S.PREF_TEXT.get(pref)
        if isinstance(ctx.get("save"), list) and "save" in ctx["save"] and p["budget_man"]:
            remember(state, budget_man=p["budget_man"], pref=pref if pref in S.PREF_TEXT else None)
        p["mode"] = p["mode"] or "laptop"
        if not p["usage"] or not p["budget_man"]:
            return pack("용도를 하나 이상 골라 주세요.", S.ask_conditions(p, "용도를 하나 이상 골라 주세요."), state), None
        extra = f" {p['prefs']}." if p["prefs"] else ""
        return None, f"용도는 {', '.join(p['usage'])}, 예산은 {p['budget_man']}만 원이에요.{extra} 추천해 주세요."
    if name == "set_usage":
        us = ctx.get("usage")
        us = us if isinstance(us, list) else []
        p["usage"] = [u for u in us if u in S.USAGES]
        if not p["usage"]:
            return pack("용도를 하나 이상 골라 주세요.", S.ask_usage(p), state), None
        if not p["mode"]:
            return pack("노트북 추천과 PC 조립 중 어느 쪽이 좋으세요?", S.welcome(), state), None
        if not p["budget_man"]:
            return pack("예산은 어느 정도로 생각하세요?", S.ask_budget(p), state), None
        return None, f"용도는 {', '.join(p['usage'])}예요. 추천해 주세요."
    if name == "set_budget":
        try:
            p["budget_man"] = max(10, min(2000, int(float(ctx.get("budget")))))
        except (TypeError, ValueError):
            return pack("예산을 다시 정해 주세요.", S.ask_budget(p), state), None
        if not p["usage"]:
            return pack("어떤 용도로 쓰실 건가요?", S.ask_usage(p), state), None
        if not p["mode"]:
            return pack("노트북 추천과 PC 조립 중 어느 쪽이 좋으세요?", S.welcome(), state), None
        return None, f"예산은 {p['budget_man']}만 원이에요. 추천해 주세요."
    if name == "pick_laptop" and ctx.get("id") in LAPTOP_BY_ID:
        state["cart"] = [ctx["id"]]
        state["last_quote"] = "laptop"
        track(state, "quote_confirm", detail="laptop")
        return pack("선택하신 노트북으로 견적서를 만들었어요.", laptop_quote(state), state), None
    if name == "show_build":
        return pack("현재 구성이에요.", S.build_view(state["build"], p), state), None
    if name == "change_part" and ctx.get("category") in CATS:
        return pack(f"{CAT_LABEL[ctx['category']]} 후보예요. 호환되는 순서로 보여드려요.",
                    S.part_options(state["build"], ctx["category"], p), state), None
    if name == "pick_part" and ctx.get("category") == "gpu" and ctx.get("id") == wizard.GPU_NONE and S.can_skip_gpu(state["build"]):
        before = dict(state["build"])
        state["build"].pop("gpu", None)
        track(state, "part_change", detail="gpu_none")
        return pack("그래픽카드 없이 내장그래픽을 쓰도록 바꿨어요.", S.build_view(state["build"], p, before=before), state), None
    if name == "pick_part" and ctx.get("category") in CATS and ctx.get("id") in PART_BY_ID \
            and PART_BY_ID[ctx["id"]]["category"] == ctx["category"]:
        before = dict(state["build"])
        state["build"][ctx["category"]] = ctx["id"]
        track(state, "part_change", detail=ctx["category"])
        return pack("부품을 바꿨어요.", S.build_view(state["build"], p, before=before), state), None
    if name == "finalize":
        if missing(state["build"]) or any(i["level"] == "error" for i in check_build(state["build"])):
            return pack("호환 문제나 빠진 부품이 있어서 확정할 수 없어요.", S.build_view(state["build"], p), state), None
        items = [{"label": f"{k} · {v['name']}", "amount": v["price_krw"],
                  **prices.cached_seller(state["build"][k])}
                 for k, v in parts_of(state["build"]).items()]
        state["last_quote"] = "build"
        track(state, "quote_confirm", detail="build")
        return pack("견적서를 만들었어요.", S.quote(items, total(state["build"]), "build", p), state), None
    if name == "guide_menu":
        return pack("궁금한 부품을 골라 보세요.", S.guide_menu(), state), None
    if name == "show_guide" and ctx.get("topic") in GUIDE_BY_ID:
        return guide_reply("", GUIDE_BY_ID[ctx["topic"]], state), None
    if name == "answer" and a.get("userMessage"):
        return None, str(a["userMessage"])[:300]
    return pack("그 동작은 지원하지 않아요.", S.error_view("지원하지 않는 동작이에요."), state), None


@app.get("/api/welcome")
def welcome():
    msg = ("안녕하세요! 노트북 추천이나 PC 조립 견적을 도와드릴게요. 어느 쪽이 좋으세요?" if S.build_enabled()
           else "안녕하세요! 노트북 고르는 걸 도와드릴게요. 스펙이 어렵다면 부품 설명부터 보셔도 돼요.")
    return pack(msg, S.welcome(), new_state())


@app.post("/api/chat")
def chat(req: ChatReq):
    state = req.state if isinstance(req.state, dict) and "profile" in req.state else new_state()
    state.setdefault("build", {})
    state.setdefault("cart", [])
    message = (req.message or "").strip()[:500]
    state.pop("_save_settings", None)
    state.pop("_track", None)                            # 브라우저가 보낸 값은 쓰지 않는다
    out = None
    if req.action:
        out, message = handle_action(req, state)
    if out is None:
        if not message:
            out = pack("", S.text_only("말씀을 입력해 주세요."), state)
        elif state.get("last_quote") and re.search(r"샀어|샀다|샀습니다|구매했|구입했|질렀", message):   # "샀어" -> 자동 저장
            out = mark_purchased(state)
        else:
            out = handle_llm(message, req, state)
    saved = state.pop("_save_settings", None)           # 조건 카드의 '내 설정으로 저장' -> 브라우저가 저장하도록 신호
    if saved is not None and "save_settings" not in out:
        out["save_settings"] = saved
    same_pc = state.pop("_same_pc", False)
    if out.get("save_my_pc") and not same_pc:            # 내 컴퓨터가 새로 저장되거나 바뀐 경우(등록·입력·구매)
        name = (req.action or {}).get("name")
        track(state, "my_pc_register", detail="purchase" if name == "mark_purchased" else "form" if name else "chat")
    events = state.pop("_track", None)
    if events:
        out["track"] = events
    return out


@app.get("/catalog.json")
def catalog():
    return FileResponse(Path(__file__).resolve().parent.parent / "catalog" / "laptop_catalog.json")


@app.get("/")
def index():
    return FileResponse(Path(__file__).resolve().parent.parent / "static" / "index.html",
                        headers={"Cache-Control": "no-cache"})   # 화면 파일은 매번 새로 확인(옛 화면이 남지 않게)


app.mount("/static", StaticFiles(directory=Path(__file__).resolve().parent.parent / "static"), name="static")
