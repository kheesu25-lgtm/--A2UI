"""다나와 부품 사양 자료(data/danawa_parts.csv) 조회. 모델명을 말하면 규칙으로 바로 찾고(AI·임베딩 불필요),
부품 질문에는 의미 검색 결과를 AI 답변의 근거로 함께 준다."""
import re

from .rag import DANAWA

# 모든 제품에 흔한 말은 모델 구분에 쓰지 않는다
COMMON = {"ddr4", "ddr5", "nvme", "pcie", "m.2", "atx", "m-atx", "itx", "sata", "sata3", "rgb", "argb", "wifi", "wifi6", "wifi6e", "wifi7", "80plus",
          "ssd", "hdd", "cpu", "gpu", "ram", "usb", "16gb", "32gb", "8gb", "1tb", "2tb", "500gb", "4tb", "8tb", "850w", "750w", "650w", "1000w",
          "5600mhz", "6000mhz", "3200mhz", "4800mhz", "7200rpm", "5400rpm", "120mm", "140mm", "1700", "1200", "1851", "am4", "am5", "lga1700", "lga1851"}
TOKEN = re.compile(r"[a-z0-9][a-z0-9.\-]*[a-z0-9]|[a-z0-9]", re.I)

CATEGORY_WORDS = {
    "CPU": ["cpu", "씨피유", "프로세서", "라이젠", "인텔", "코어"], "쿨러/튜닝": ["쿨러", "냉각", "수랭", "공랭"],
    "메인보드": ["메인보드", "마더보드", "보드", "칩셋"], "RAM": ["램", "ram", "메모리"], "그래픽카드(GPU)": ["그래픽", "gpu", "지포스", "라데온", "rtx", "rx "],
    "SSD": ["ssd", "에스에스디"], "HDD": ["hdd", "하드디스크", "하드"], "케이스": ["케이스"], "파워": ["파워", "psu", "전원"]}
ASK_WORDS = ["스펙", "사양", "정보", "알려", "어때", "어떤", "뭐", "성능", "비교", "vs", "특징", "얼마나", "몇", "?"]

KEY_SPECS = {
    "CPU": ["소켓 구분", "코어 수", "스레드 수", "메모리 규격", "최대 클럭", "TDP", "내장그래픽", "시네벤치R23(멀티)"],
    "쿨러/튜닝": ["냉각 방식", "공랭 형태", "TDP", "색상", "A/S"],
    "메인보드": ["CPU 소켓", "세부 칩셋", "메모리 종류", "폼팩터", "VGA 연결", "전원부"],
    "RAM": ["제품 분류", "메모리 용량", "동작클럭", "램타이밍", "램개수"],
    "그래픽카드(GPU)": ["NVIDIA 칩셋", "AMD 칩셋", "메모리 용량", "인터페이스", "권장 파워용량", "전원 포트"],
    "SSD": ["폼팩터", "인터페이스", "용량", "순차읽기", "순차쓰기", "메모리 타입"],
    "HDD": ["디스크 용량", "인터페이스", "회전수", "버퍼 용량", "전송 속도"],
    "케이스": ["제품 분류", "VGA 길이", "CPU쿨러 높이", "케이스 크기"],
    "파워": ["정격출력", "80PLUS인증", "케이블연결", "ATX12V 규격", "깊이"],
}


def _tokens(text):
    return {t.lower() for t in TOKEN.findall(text) if t.lower() not in COMMON and (any(c.isdigit() for c in t) and len(t) >= 3)}


_ITEM_TOKENS = [_tokens(d["title"]) for d in DANAWA]


def is_ask(message):
    m = message.lower()
    return any(w in m for w in ASK_WORDS)


def find_by_model(message, limit=3):
    """말 속의 모델명(숫자가 든 영문·숫자 토큰: 9800X3D, 5060, B850M 등)이 제품명에 들어 있는 제품. 많이 겹치는 순."""
    q = _tokens(message)
    if not q:
        return _find_by_words(message, limit)
    scored = []
    for d, toks in zip(DANAWA, _ITEM_TOKENS):
        hit = len(q & toks)
        # 'rtx 5060 ti'처럼 띄어 쓴 경우를 위해 제품명 전체에서도 확인
        if not hit:
            name = d["title"].lower().replace(" ", "")
            hit = sum(1 for t in q if t in name)
        if hit:
            name = d["title"].lower()
            words = set(re.findall(r"[a-z0-9]{2,}", message.lower()))
            extra = sum(1 for w in words if w in set(re.findall(r"[a-z0-9]{2,}", name)))      # ti, super 같은 접미사까지 맞으면 앞에 둔다
            scored.append((hit * 10 + extra, -d["rank"], d))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [d for _, _, d in scored[:limit]]


def has_part_words(message):
    m = message.lower()
    return any(w in m for ws in CATEGORY_WORDS.values() for w in ws)


def key_rows(d, n=8):
    """카드에 보여줄 핵심 사양 [{label, value}]. 분류별 대표 항목이 모자라면 앞쪽 항목으로 채운다."""
    specs = d["specs"]
    rows = []
    for want in KEY_SPECS.get(d["category"], []):
        for k, v in specs:
            if want in k and not any(r["label"] == re.sub(r"^\[[^\]]*\]\s*", "", k) for r in rows):
                rows.append({"label": re.sub(r"^\[[^\]]*\]\s*", "", k), "value": v[:44]})
                break
    if len(rows) < 4:
        for k, v in specs:
            lab = re.sub(r"^\[[^\]]*\]\s*", "", k)
            if k.startswith("[KC") or "인증" in k or lab in [r["label"] for r in rows] or lab == "제조회사":
                continue
            rows.append({"label": lab, "value": v[:44]})
            if len(rows) >= 6:
                break
    return rows[:n]


def context_text(items):
    """AI 답변의 근거로 줄 요약(제품명 + 핵심 사양)"""
    return "\n".join(f"- [{d['category']}] {d['title']} (다나와 인기 {d['rank']}위): " + ", ".join(f"{r['label']} {r['value']}" for r in key_rows(d, 10)) for d in items)


def _find_by_words(message, limit):
    """숫자 모델명이 없는 제품(예: 'DAVEN D7')은 제품명 영문 단어가 2개 이상 겹칠 때만 찾는다."""
    words = {w for w in re.findall(r"[a-z0-9]{2,}", message.lower()) if w not in COMMON and w not in ("pc", "vs", "cpu", "gpu", "ram", "ssd", "hdd")}
    if len(words) < 2:
        return []
    scored = []
    for d in DANAWA:
        tw = set(re.findall(r"[a-z0-9]{2,}", d["title"].lower()))
        hit = len(words & tw)
        if hit >= 2:
            scored.append((hit, -d["rank"], d))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [d for _, _, d in scored[:limit]]
