"""PC를 부품별로 하나씩 고르는 흐름(CPU -> 메인보드 -> 메모리 -> 그래픽 -> 저장장치 -> 파워 -> 케이스)의 후보 계산.
호환성·게임 영향·예산은 모두 서버 규칙으로 계산한다(AI 호출 없음).
"""
from .compat import CATS, CAT_LABEL, check_build, total
from .rag import GAME_BY_ID, PART_BY_ID, PARTS
from . import pcfit

GPU_NONE = "none"                       # '그래픽카드 없이(내장그래픽)' 선택지의 id
GPU_IDX = CATS.index("gpu")


def gpu_decided(step):
    """그래픽카드 단계를 지났는지(지나기 전에는 '내장그래픽 없는 CPU' 경고를 내지 않는다)"""
    return step > GPU_IDX


def compat_problem(build, cat, pid, step):
    """이 부품을 넣으면 이미 고른 부품과 안 맞는 이유(없으면 None)"""
    b = dict(build)
    if pid == GPU_NONE:
        b.pop("gpu", None)
    else:
        b[cat] = pid
    for i in check_build(b):
        if i["level"] != "error" or cat not in i["cats"]:
            continue
        if "gpu" in i["cats"] and cat != "gpu" and not gpu_decided(step):   # 그래픽을 아직 안 골랐으니 보류
            continue
        return i["msg"]
    return None


def component_fit(cat, pid, titles):
    """이 부품 하나가 고른 게임·AI의 요구를 얼마나 채우는지(다른 부품은 충분하다고 가정). 해당 없으면 None."""
    games = [GAME_BY_ID[t] for t in titles if t in GAME_BY_ID]
    if not games or cat not in ("cpu", "gpu", "ram"):
        return None
    q = {"cpu": 9, "gpu": 9, "ram": 999, "vram": 99}
    amd = False
    if cat == "cpu":
        q["cpu"] = pcfit.CPU_LV.get(pid, 0)
    elif cat == "gpu":
        q["gpu"], q["vram"] = pcfit.GPU_LV.get(pid, 0), pcfit.GPU_VRAM.get(pid, 0)
        amd = str(pid).startswith("rx")
    else:
        q["ram"] = PART_BY_ID[pid]["gb"]
    n = {"rec": 0, "min": 0, "low": 0}
    for g in games:
        n[pcfit.evaluate_player(q, g, amd)["status"]] += 1
    n["total"] = len(games)
    return n


def _reserve(cat, build):
    """남은 부품을 가장 싼 것으로 채웠을 때의 최소 비용(그래픽카드는 없어도 되므로 제외)"""
    left = [c for c in CATS[CATS.index(cat) + 1:] if c != "gpu" and c not in build]
    return sum(min(p["price_krw"] for p in PARTS if p["category"] == c) for c in left)


def options(build, cat, profile, step):
    """이번 단계 후보 목록(고를 수 있는 것 먼저, 게임을 잘 돌리는 순서). 각 항목: id, name, price, spec, status, notes, disabled, tag"""
    titles = profile.get("titles") or []
    budget = (profile.get("budget_man") or 0) * 10000
    base = total(build)
    reserve = _reserve(cat, build)
    cands = [p for p in PARTS if p["category"] == cat]
    items = []
    if cat == "gpu" and build.get("cpu") and PART_BY_ID[build["cpu"]]["igpu"]:
        cands = cands + [{"id": GPU_NONE, "name": "그래픽카드 없이 (내장그래픽)", "price_krw": 0, "spec": "CPU 내장그래픽 사용"}]
    for p in cands:
        pid = p["id"]
        problem = compat_problem(build, cat, pid, step)
        fit = component_fit(cat, pid, titles)
        over = bool(budget) and base + p["price_krw"] + reserve > budget * 1.1
        notes = []
        if problem:
            notes.append(("error", problem))
        else:
            if fit:
                if fit["rec"] == fit["total"]:
                    notes.append(("ok", f"내 게임 {fit['total']}개 모두 쾌적" if fit["total"] > 1 else "내 게임이 쾌적해요"))
                else:
                    if fit["low"]:
                        notes.append(("warn", f"내 게임 중 {fit['low']}개가 부족해요"))
                    if fit["min"]:
                        notes.append(("warn", f"{fit['min']}개는 돌아가는 정도예요(권장 미달)"))
            if over:
                notes.append(("warn", "예산을 넘을 수 있어요"))
        status = "error" if problem else ("warn" if (over or (fit and fit["rec"] < fit["total"])) else "ok")
        items.append({"id": pid, "name": p["name"], "price": p["price_krw"], "spec": p["spec"], "status": status, "notes": notes,
                      "disabled": bool(problem), "tag": "",
                      "_key": (bool(problem), status != "ok", -(fit["rec"] if fit else 0), (fit["low"] if fit else 0), p["price_krw"])})
    items.sort(key=lambda x: x["_key"])
    for x in items:
        x.pop("_key")
    best = next((x for x in items if not x["disabled"] and x["status"] == "ok"), None)
    if best and (titles or len(items) > 1):
        best["tag"] = "추천"
    return items


def truncate(build, step):
    """step 이후(포함) 단계의 선택을 지운다(앞 부품이 바뀌면 뒤 부품은 다시 확인해야 하므로)"""
    return {c: v for c, v in build.items() if CATS.index(c) < step}


def apply_choice(build, step, pid):
    """선택을 반영한다. -> (새 build, 오류 문구 또는 None)"""
    cat = CATS[step]
    if not isinstance(pid, str):
        return build, "고를 수 없는 부품이에요."
    if cat == "gpu" and pid == GPU_NONE:
        cpu = build.get("cpu")
        if not cpu or not PART_BY_ID[cpu]["igpu"]:
            return build, "이 CPU는 내장그래픽이 없어서 그래픽카드가 필요해요."
        b = dict(build)
        b.pop("gpu", None)
        return b, None
    if pid not in PART_BY_ID or PART_BY_ID[pid]["category"] != cat:
        return build, "고를 수 없는 부품이에요."
    problem = compat_problem(build, cat, pid, step)
    if problem:
        return build, problem
    b = dict(build)
    b[cat] = pid
    return b, None


def auto_fill(build, step, profile):
    """남은 단계를 추천 순서의 첫 후보로 채운다. -> (build, 마지막으로 채운 단계+1, 막힌 이유 또는 None)"""
    b = dict(build)
    s = step
    while s < len(CATS):
        opts = [o for o in options(b, CATS[s], profile, s) if not o["disabled"]]
        if not opts:
            return b, s, f"{CAT_LABEL[CATS[s]]}은(는) 지금 구성과 호환되는 후보가 없어요."
        b, err = apply_choice(b, s, opts[0]["id"])
        if err:
            return b, s, err
        s += 1
    return b, s, None
