"""PC 맞춤: 게임·AI 요구사양과 내 구성을 비교하고, 예산 안에서 가장 잘 돌리는 호환 구성을 찾는다.
모두 서버 규칙(코드)으로 계산한다. 수준(1~5)과 요구사양 값은 공식 수치가 아닌 '추정'이므로 발표 전 검수/교체가 필요하다.
"""
from .compat import parts_of, total
from .rag import GAME_BY_ID, GAMES, PARTS, PART_BY_ID

# 부품 수준(대략): 0 = 내장/없음
CPU_LV = {"r5-5600": 3, "i5-13400": 3, "i5-14400f": 3, "r5-7600": 4, "r7-7700": 4, "r7-7800x3d": 5, "i7-14700k": 5}
GPU_LV = {"rtx3050": 1, "rx7600": 2, "rtx4060": 3, "rtx4060ti": 3, "rx7800xt": 4, "rtx4070s": 4, "rtx4080s": 5}
GPU_VRAM = {"rtx3050": 6, "rx7600": 8, "rtx4060": 8, "rtx4060ti": 8, "rx7800xt": 16, "rtx4070s": 12, "rtx4080s": 16}
KEYS = ("cpu", "gpu", "ram", "vram")
KEY_LABEL = {"cpu": "CPU", "gpu": "그래픽 성능", "ram": "메모리", "vram": "그래픽 메모리(VRAM)"}


def player(build):
    P = parts_of(build)
    gid = build.get("gpu")
    return {"cpu": CPU_LV.get(build.get("cpu"), 0), "gpu": GPU_LV.get(gid, 0), "vram": GPU_VRAM.get(gid, 0),
            "ram": P["ram"]["gb"] if "ram" in P else 0}


def _meets(q, need):
    return all(q[k] >= need.get(k, 0) for k in KEYS)


def hints(q, need):
    """부족한 항목을 채우는 가장 저렴한 부품 안내 -> [(문구, 가격 또는 None)]"""
    out = []
    if q["gpu"] < need.get("gpu", 0) or q["vram"] < need.get("vram", 0):
        c = [p for p in PARTS if p["category"] == "gpu" and GPU_LV[p["id"]] >= need.get("gpu", 0)
             and GPU_VRAM[p["id"]] >= need.get("vram", 0)]
        if c:
            p = min(c, key=lambda p: p["price_krw"])
            out.append((f"그래픽카드 {p['name']} 이상", p["price_krw"]))
        else:
            out.append(("더 높은 그래픽카드", None))
    if q["cpu"] < need.get("cpu", 0):
        c = [p for p in PARTS if p["category"] == "cpu" and CPU_LV[p["id"]] >= need["cpu"]]
        if c:
            p = min(c, key=lambda p: p["price_krw"])
            out.append((f"CPU {p['name']} 이상", p["price_krw"]))
        else:
            out.append(("더 높은 CPU", None))
    if q["ram"] < need.get("ram", 0):
        out.append((f"메모리 {need['ram']}GB 이상", None))
    return out


def evaluate_player(q, game, amd=False):
    """q = {cpu,gpu,ram,vram}(수준) -> {name, kind, status: rec|min|low, label, detail, note, ai}"""
    q = dict(q)
    amd_note = ""
    if game["kind"] == "ai" and amd:                      # AMD는 AI 도구 호환·성능이 제한적
        q["gpu"], q["vram"] = max(0, q["gpu"] - 1), int(q["vram"] * 0.75)
        amd_note = " (AMD 그래픽은 AI 도구 호환이 제한될 수 있어요)"
    if _meets(q, game["rec"]):
        st, label, detail = "rec", "쾌적해요", "권장 사양을 넘어요. 높은 옵션으로도 즐길 수 있어요." + amd_note
    elif _meets(q, game["min"]):
        h = [t for t, _ in hints(q, game["rec"])]
        st, label = "min", "돌아가요"
        detail = "최소 사양은 넘지만 권장에는 못 미쳐요. 옵션을 낮추면 안정적이에요." + (f" 더 좋게 하려면: {', '.join(h)}." if h else "") + amd_note
    else:
        h = [t for t, _ in hints(q, game["min"])]
        st, label = "low", "부족해요"
        detail = "최소 사양에 못 미쳐요." + (f" 필요한 것: {', '.join(h)}." if h else "") + amd_note
    ai = None
    if game.get("source") == "ai":
        ai = {"raw_min": game.get("raw_min", ""), "raw_rec": game.get("raw_rec", ""), "sources": game.get("sources", []),
              "grounded": bool(game.get("grounded"))}
    return {"name": game["name"], "kind": game["kind"], "status": st, "label": label, "detail": detail,
            "note": game.get("note", ""), "ai": ai}


def evaluate(build, game):
    return evaluate_player(player(build), game, amd=str(build.get("gpu", "")).startswith("rx"))


RES_STEP = {"FHD": 0, "QHD": 1, "4K": 2}


def uplift(game, target):
    """목표 해상도·FPS·무거운 작업 여부를 반영해 요구 수준을 올린 사본(추정). target 없으면 그대로."""
    if not target:
        return game
    g = {**game, "min": dict(game["min"]), "rec": dict(game["rec"])}
    step = RES_STEP.get(target.get("res"), 0)
    fps = target.get("fps") or 0
    heavy = bool(target.get("heavy"))
    for d in (g["min"], g["rec"]):
        if d.get("gpu", 0) > 0 or step:
            d["gpu"] = min(5, d.get("gpu", 0) + step)
            d["vram"] = d.get("vram", 0) + 4 * step
    if fps >= 144:
        g["rec"]["gpu"] = min(5, g["rec"].get("gpu", 0) + 1)
        g["rec"]["cpu"] = min(5, g["rec"].get("cpu", 0) + 1)
    if heavy:
        g["rec"]["ram"] = max(32, g["rec"].get("ram", 0))
        g["rec"]["cpu"] = min(5, g["rec"].get("cpu", 0) + 1)
    for k in KEYS:                                   # 권장은 항상 최소 이상
        g["rec"][k] = max(g["rec"].get(k, 0), g["min"].get(k, 0))
    return g


def _games(ids, target=None):
    return [uplift(GAME_BY_ID[i], target) for i in ids if i in GAME_BY_ID]


def target_caption(target):
    if not target:
        return ""
    bits = [target.get("res")] if target.get("res") else []
    if target.get("fps"):
        bits.append(f"{target['fps']}fps")
    if target.get("heavy"):
        bits.append("무거운 작업")
    return " · ".join(bits)


def evaluate_all(build, ids, mine=None, target=None):
    """추천 PC 기준 평가. mine(내 PC 사양)이 있으면 같은 게임을 내 PC로 평가한 결과를 row['mine']에 붙인다."""
    from . import mypc
    rows = []
    for g in _games(ids, target):
        r = evaluate(build, g)
        if mine:
            m = evaluate_player(mypc.as_player(mine), g, amd=bool(mine.get("amd")))
            r["mine"] = {"status": m["status"], "label": m["label"], "detail": m["detail"]}
        rows.append(r)
    return rows


def evaluate_mine(mine, ids, target=None):
    from . import mypc
    q, amd = mypc.as_player(mine), bool(mine.get("amd"))
    return [evaluate_player(q, g, amd) for g in _games(ids, target)]


def upgrade_plan(mine, ids, target=None):
    """내 PC를 고른 게임·AI 모두 '쾌적'하게 만들려면 뭘 바꿔야 하는지. 새로 사는 것과 비교할 수 있게 대략 비용도."""
    from . import mypc
    q = mypc.as_player(mine)
    need = {k: 0 for k in KEYS}
    for g in _games(ids, target):
        for k in KEYS:
            need[k] = max(need[k], g["rec"].get(k, 0))
    hs = hints(q, need)
    priced = [p for _, p in hs if p]
    return {"hints": [t for t, _ in hs], "est_krw": sum(priced) if priced else None, "need": need,
            "partial": any(p is None for _, p in hs)}


def _score(build, games):
    return sum({"rec": 2, "min": 1, "low": 0}[evaluate(build, g)["status"]] for g in games)


def _cheapest(cat, pred):
    c = [p for p in PARTS if p["category"] == cat and pred(p)]
    return min(c, key=lambda p: p["price_krw"]) if c else None


def suggest_build(ids, budget_won, target=None):
    """고른 게임·AI를 가장 잘 돌리는(같으면 가장 싼) 호환 구성. -> (build, 예산 안인지)"""
    games = _games(ids, target)
    cpus = [p for p in PARTS if p["category"] == "cpu"]
    mbs = [p for p in PARTS if p["category"] == "mb"]
    rams = [p for p in PARTS if p["category"] == "ram"]
    gpus = [p for p in PARTS if p["category"] == "gpu"] + [None]
    limit = budget_won * 1.1

    def search(ssd_id):
        best = None
        for cpu in cpus:
            for mb in (m for m in mbs if m["socket"] == cpu["socket"]):
                for ram in (r for r in rams if r["type"] == mb["mem_type"]):
                    for gpu in gpus:
                        if gpu is None and not cpu["igpu"]:
                            continue
                        need = cpu["tdp"] + (gpu["tdp"] if gpu else 0) + 100
                        psu = _cheapest("psu", lambda p: p["watts"] >= need * 1.3) or _cheapest("psu", lambda p: p["watts"] >= need)
                        case = _cheapest("case", lambda p: mb["form"] in p["forms"] and (gpu is None or gpu["length_mm"] <= p["max_gpu_mm"]))
                        if not psu or not case:
                            continue
                        b = {"cpu": cpu["id"], "mb": mb["id"], "ram": ram["id"], "ssd": ssd_id, "psu": psu["id"], "case": case["id"]}
                        if gpu:
                            b["gpu"] = gpu["id"]
                        price = total(b)
                        cand = (price <= limit, _score(b, games), -price, b)
                        if best is None or cand[:3] > best[:3]:
                            best = cand
        return best

    best = search("nvme-1t")
    if best and not best[0]:                      # 1TB로는 예산 초과면 500GB로 다시
        alt = search("nvme-500")
        if alt and (alt[0], alt[1], alt[2]) > (best[0], best[1], best[2]):
            best = alt
    if best is None:
        return {}, False
    return best[3], best[0]


def guess_titles(message):
    m = message.lower()
    return [g["id"] for g in GAMES if any(a.lower() in m for a in g["aliases"]) and not g.get("source")]
