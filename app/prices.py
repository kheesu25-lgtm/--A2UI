"""ReefAPI의 다나와 카탈로그와 판매처 가격을 조회한다."""
import json
import os
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from .rag import DATA, PART_BY_ID

API_URL = "https://api.reefapi.com/danawa/v1"
TTL = 15 * 60                      # 같은 검색은 15분간 재사용(호출 한도·속도)
HISTORY = DATA / "price_history.json"
_cache = {}                        # query -> (만료시각, offers)

# 부품 -> (검색어, 제목에 반드시 있어야 하는 패턴들, 있으면 안 되는 패턴들). 패턴은 소문자 제목에 re.search.
# 케이스처럼 제품마다 다른 부품은 비교에서 제외한다(SKIP).
SKIP = {"case-matx", "case-compact", "case-atx", "case-itx"}
NOT_PARTS = [r"노트북", r"so-?dimm", r"케이블", r"방열판만", r"중고"]
MATCH = {
    "r5-7600": ("라이젠5 7600", [r"\b7600\b"], [r"7600\s*x", r"x3d"]),
    "r7-7700": ("라이젠7 7700", [r"\b7700\b"], [r"7700\s*x", r"x3d"]),
    "r7-7800x3d": ("라이젠7 7800X3D", [r"7800\s*x3d"], []),
    "r5-5600": ("라이젠5 5600", [r"\b5600\b"], [r"5600\s*(x|g|gt)", r"x3d"]),
    "i5-14400f": ("인텔 i5-14400F", [r"14400\s*f"], []),
    "i5-13400": ("인텔 i5-13400", [r"13400"], [r"13400\s*f"]),
    "i7-14700k": ("인텔 i7-14700K", [r"14700\s*k"], [r"14700\s*kf"]),
    "b650m": ("B650M 메인보드 DDR5", [r"b650\s*m"], []),
    "b650-atx": ("B650 메인보드 ATX DDR5", [r"b650"], [r"b650\s*(m|i|e)\b", r"mini|micro|itx|matx"]),
    "b650i": ("B650I 메인보드 ITX", [r"b650\s*i"], []),
    "b550m": ("B550M 메인보드", [r"b550\s*m"], [r"ddr5"]),
    "b760m-d5": ("B760M 메인보드 DDR5", [r"b760\s*m", r"ddr5"], []),
    "b760m-d4": ("B760M 메인보드 DDR4", [r"b760\s*m", r"ddr4"], []),
    "z790": ("Z790 메인보드 DDR5", [r"z790"], []),
    "ddr5-16": ("DDR5 16GB 데스크탑 메모리", [r"ddr5", r"\b16\s?gb|8\s?gb\s?x\s?2"], [r"32\s?gb", r"64\s?gb"]),
    "ddr5-32": ("DDR5 32GB 데스크탑 메모리", [r"ddr5", r"\b32\s?gb|16\s?gb\s?x\s?2"], [r"64\s?gb"]),
    "ddr5-64": ("DDR5 64GB 데스크탑 메모리", [r"ddr5", r"\b64\s?gb|32\s?gb\s?x\s?2"], []),
    "ddr4-16": ("DDR4 16GB 데스크탑 메모리", [r"ddr4", r"\b16\s?gb|8\s?gb\s?x\s?2"], [r"32\s?gb", r"64\s?gb"]),
    "ddr4-32": ("DDR4 32GB 데스크탑 메모리", [r"ddr4", r"\b32\s?gb|16\s?gb\s?x\s?2"], [r"64\s?gb"]),
    "rtx3050": ("RTX 3050 6GB 그래픽카드", [r"3050", r"6\s?gb"], []),
    "rx7600": ("라데온 RX 7600 그래픽카드", [r"7600"], [r"7600\s*xt"]),
    "rtx4060": ("RTX 4060 8GB 그래픽카드", [r"4060"], [r"4060\s*ti"]),
    "rtx4060ti": ("RTX 4060 Ti 8GB 그래픽카드", [r"4060\s*ti"], []),
    "rx7800xt": ("라데온 RX 7800 XT 그래픽카드", [r"7800\s*xt"], []),
    "rtx4070s": ("RTX 4070 SUPER 그래픽카드", [r"4070\s*super"], [r"4070\s*ti"]),
    "rtx4080s": ("RTX 4080 SUPER 그래픽카드", [r"4080\s*super"], []),
    "nvme-500": ("NVMe SSD 500GB", [r"nvme|m\.?2", r"\b500\s?gb|\b0\.5\s?tb"], []),
    "nvme-1t": ("NVMe SSD 1TB", [r"nvme|m\.?2", r"\b1\s?tb|\b1000\s?gb"], []),
    "nvme-2t": ("NVMe SSD 2TB", [r"nvme|m\.?2", r"\b2\s?tb"], []),
    "sata-1t": ("SATA SSD 1TB", [r"sata", r"\b1\s?tb|\b1000\s?gb"], [r"nvme"]),
    **{f"psu-{w}": (f"파워서플라이 {w}W 80PLUS", [rf"\b{w}\s?w\b"], []) for w in (450, 550, 650, 750, 850, 1000)},
}


class PriceError(Exception):
    """사용자에게 보여 줄 수 있는 가격 조회 오류"""


def has_key():
    return bool(os.getenv("REEFAPI_KEY", "").strip())


def _http_post(url, headers, payload, timeout=20):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        messages = {
            401: "ReefAPI 키를 확인해 주세요.",
            403: "ReefAPI 호출 권한을 확인해 주세요.",
            402: "ReefAPI 크레딧이 부족해요.",
            429: "쇼핑 API 호출 한도를 넘었어요. 잠시 후 다시 시도해 주세요.",
        }
        raise PriceError(messages.get(exc.code, f"쇼핑 API 오류({exc.code})")) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise PriceError("쇼핑 API에 연결하지 못했어요.") from exc


def _call(action, payload, post):
    headers = {"x-api-key": os.getenv("REEFAPI_KEY", "").strip(), "content-type": "application/json"}
    try:
        result = json.loads(post(f"{API_URL}/{action}", headers, payload))
    except (ValueError, TypeError) as exc:
        raise PriceError("쇼핑 API 응답을 읽지 못했어요.") from exc
    if not isinstance(result, dict) or result.get("ok") is not True:
        error = result.get("error") if isinstance(result, dict) else None
        if isinstance(error, dict) and error.get("code") == "UPSTREAM_HTTP":
            raise PriceError("다나와에서 가격 데이터를 받지 못했어요. 잠시 후 다시 시도해 주세요.")
        raise PriceError("ReefAPI에서 가격 요청을 처리하지 못했어요.")
    data = result.get("data")
    if not isinstance(data, dict):
        raise PriceError("쇼핑 API 응답 형식이 달라요.")
    return data


def _strip(value):
    return re.sub(r"<[^>]+>", "", str(value or "")).strip()


def _product_ids(results, must, mustnot):
    for result in results:
        if not isinstance(result, dict) or result.get("row_type") != "product":
            continue
        title = _strip(result.get("title"))
        for variant in result.get("variants") or []:
            if isinstance(variant, dict) and _matches(
                f"{title} {_strip(variant.get('label'))}", must, mustnot
            ):
                yield str(variant.get("product_id") or "")
        if _matches(title, must, mustnot):
            yield str(result.get("product_id") or "")


def _offer_rows(value):
    """판매처 그룹과 그 안의 판매 항목을 읽는다."""
    if isinstance(value, list):
        for item in value:
            yield from _offer_rows(item)
    elif isinstance(value, dict):
        if "price" in value and (value.get("mall") or value.get("mall_name")):
            yield value
        else:
            for item in value.values():
                if isinstance(item, (dict, list)):
                    yield from _offer_rows(item)


def _offers_from(data):
    out = []
    for item in _offer_rows(data):
        if item.get("payment") == "cash":
            continue
        try:
            price = int(str(item.get("price", "")).replace(",", ""))
        except ValueError:
            continue
        link = str(item.get("buy_link") or item.get("buy_url") or item.get("link") or item.get("url") or "")
        mall = _strip(item.get("mall") or item.get("mall_name"))
        if price > 0 and mall and link.startswith("https://"):
            out.append({"title": _strip(item.get("title") or item.get("item_title")), "mall": mall, "price": price, "link": link})
    return out


def search(query, must, mustnot, post=None, now=time.time):
    """카탈로그에서 일치하는 상품 한 건의 카드 결제 가능 판매처를 조회한다."""
    post = post or _http_post
    hit = _cache.get(query)
    if hit and hit[0] > now():
        return hit[1]
    data = _call("search", {"query": query, "scope": "catalog"}, post)
    if not isinstance(data.get("results"), list):
        raise PriceError("다나와 검색 결과 형식이 달라요.")
    product_id = next((pid for pid in _product_ids(data["results"], must, mustnot) if pid.isdecimal()), None)
    offers = _offers_from(_call("offers", {"product_id": product_id}, post)) if product_id else []
    _cache[query] = (now() + TTL, offers)
    return offers


def _matches(title, must, mustnot):
    t = title.lower()
    return all(re.search(p, t) for p in must) and not any(re.search(p, t) for p in mustnot + NOT_PARTS)


def best_offers(part_id, get=None, now=time.time):
    """-> {"status": ok|nomatch|skipped, "offers": [최저가순 최대 3개(쇼핑몰 중복 제거)], "n": 매칭 수}"""
    if part_id in SKIP or part_id not in MATCH:
        return {"status": "skipped", "offers": [], "n": 0}
    query, must, mustnot = MATCH[part_id]
    return _rank_offers(search(query, must, mustnot, get, now), must, mustnot)


def cached_seller(part_id, now=time.time):
    """최근 가격 비교에서 확인한 판매처를 추가 API 호출 없이 가져온다."""
    if part_id in SKIP or part_id not in MATCH:
        return {}
    query, must, mustnot = MATCH[part_id]
    hit = _cache.get(query)
    if not hit or hit[0] <= now():
        return {}
    offers = _rank_offers(hit[1], must, mustnot)["offers"]
    return {"seller": offers[0]["mall"], "sellerUrl": offers[0]["link"]} if offers else {}


def _rank_offers(offers, must, mustnot):
    ms = [o for o in offers if not o["title"] or _matches(o["title"], must, mustnot)]
    if not ms:
        return {"status": "nomatch", "offers": [], "n": 0}
    seen, picked = set(), []
    for o in sorted(ms, key=lambda o: o["price"]):
        if o["mall"] not in seen:
            seen.add(o["mall"])
            picked.append({"mall": o["mall"], "price": o["price"], "link": o["link"]})
        if len(picked) == 3:
            break
    return {"status": "ok", "offers": picked, "n": len(ms)}


def compare_build(build, get=None, now=time.time):
    """구성의 부품별 최저가. -> {"rows": [...], "total": 최저가 합계(조회된 부품만), "found": n, "count": 전체, "errors": [...]}"""
    ids = [(cat, pid) for cat, pid in build.items() if pid in PART_BY_ID]
    results, errors = {}, []

    def one(pid):
        try:
            return pid, best_offers(pid, get, now), None
        except PriceError as e:
            return pid, None, str(e)

    with ThreadPoolExecutor(max_workers=5) as ex:
        for pid, r, err in ex.map(lambda x: one(x[1]), ids):
            if err:
                errors.append(err)
            results[pid] = r
    rows, total, found = [], 0, 0
    for cat, pid in ids:
        p, r = PART_BY_ID[pid], results.get(pid)
        row = {"category": cat, "name": p["name"], "status": (r or {"status": "error"})["status"], "offers": (r or {}).get("offers", [])}
        if row["offers"]:
            best = row["offers"][0]["price"]
            row["best"], total, found = best, total + best, found + 1
            row["trend"] = record(pid, best, now)
        rows.append(row)
    return {"rows": rows, "total": total, "found": found, "count": len(ids), "errors": list(dict.fromkeys(errors))}


def record(pid, price, now=time.time):
    """조회한 최저가를 기록하고, 직전 기록 대비 변화를 돌려준다(가격 하락 알람의 기반). 기록 실패는 무시한다."""
    try:
        hist = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else {}
        rows = hist.get(pid, [])
        prev = rows[-1]["price"] if rows else None
        if not rows or rows[-1]["price"] != price:
            rows.append({"ts": int(now()), "price": price})
            hist[pid] = rows[-30:]
            HISTORY.write_text(json.dumps(hist, ensure_ascii=False), encoding="utf-8")
        return {"prev": prev, "diff": (price - prev) if prev is not None else None}
    except (OSError, ValueError):
        return {"prev": None, "diff": None}
