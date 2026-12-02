"""PC 조립 호환성 검사와 견적 합계 (모델이 아니라 서버 함수가 계산한다)."""
from .rag import PART_BY_ID

CATS = ["cpu", "mb", "ram", "gpu", "ssd", "psu", "case"]
CAT_LABEL = {"cpu": "CPU", "mb": "메인보드", "ram": "메모리", "gpu": "그래픽카드",
             "ssd": "저장장치", "psu": "파워", "case": "케이스"}
REQUIRED = ["cpu", "mb", "ram", "ssd", "psu", "case"]  # gpu는 내장그래픽 CPU면 선택


def parts_of(build):
    return {c: PART_BY_ID[i] for c, i in build.items() if i in PART_BY_ID}


def total(build):
    return sum(p["price_krw"] for p in parts_of(build).values())


def check_build(build):
    """-> list of {level: 'error'|'warn', msg, cats}. 비어 있으면 호환 OK."""
    p = parts_of(build)
    out = []
    cpu, mb, ram, gpu, psu, case = (p.get(k) for k in ("cpu", "mb", "ram", "gpu", "psu", "case"))
    if cpu and mb and cpu["socket"] != mb["socket"]:
        out.append(dict(level="error", cats=["cpu", "mb"],
                        msg=f"CPU 소켓({cpu['socket']})과 메인보드 소켓({mb['socket']})이 맞지 않아요."))
    if mb and ram and mb["mem_type"] != ram["type"]:
        out.append(dict(level="error", cats=["mb", "ram"],
                        msg=f"메인보드는 {mb['mem_type']}인데 메모리는 {ram['type']}예요."))
    if mb and case and mb["form"] not in case["forms"]:
        out.append(dict(level="error", cats=["mb", "case"],
                        msg=f"{mb['form']} 보드는 이 케이스에 들어가지 않아요."))
    if gpu and case and gpu["length_mm"] > case["max_gpu_mm"]:
        out.append(dict(level="error", cats=["gpu", "case"],
                        msg=f"그래픽카드({gpu['length_mm']}mm)가 케이스 허용 길이({case['max_gpu_mm']}mm)보다 길어요."))
    if cpu and not gpu and not cpu["igpu"]:
        out.append(dict(level="error", cats=["cpu", "gpu"],
                        msg="이 CPU는 내장그래픽이 없어서 그래픽카드가 필요해요."))
    if psu and cpu:
        need = cpu["tdp"] + (gpu["tdp"] if gpu else 0) + 100  # 나머지 부품 100W 가정
        if psu["watts"] < need:
            out.append(dict(level="error", cats=["psu"],
                            msg=f"파워 {psu['watts']}W로는 부족해요. 최소 {need}W 이상이 필요해요."))
        elif psu["watts"] < need * 1.3:
            out.append(dict(level="warn", cats=["psu"],
                            msg=f"파워 여유가 적어요. 권장 {int(need * 1.3)}W 이상이에요."))
    return out


def missing(build):
    return [c for c in REQUIRED if c not in build]


def status_of(build):
    iss = check_build(build)
    if any(i["level"] == "error" for i in iss):
        return "error"
    return "warn" if iss else "ok"


def part_status_in(build, cat, part_id):
    """build의 cat 자리를 part_id로 바꿨을 때 그 부품이 관련된 문제가 있는지."""
    b = dict(build)
    b[cat] = part_id
    iss = [i for i in check_build(b) if cat in i["cats"]]
    if any(i["level"] == "error" for i in iss):
        return "error"
    return "warn" if iss else "ok"
