"""PC 맞추기의 '용도별 질문': 먼저 용도를 하나 고르고, 용도마다 다른 세부 질문을 한다.
세부 질문은 선택지(칩)와 직접 입력(글)을 함께 쓴다. 채팅 입력창으로 한 번에 적어도 된다.

질문 종류(type):
  titles  DB에 있는 게임·AI(id)를 칩으로 고르고, 그 밖에는 직접 입력(AI가 사양을 찾아옴)
  names   프로그램 이름 칩(이름 그대로) + 직접 입력 -> 이름으로 사양을 찾아온다
  res     목표 해상도(FHD/QHD/4K)        fps   목표 FPS
  heavy   값이 big/many 이면 '무거운 작업'으로 보고 요구 수준을 올린다
  note    참고용(요구 수준에는 반영하지 않음)
"""

USES = [
    {"id": "game", "label": "게임", "generic": "use-game",
     "asks": ["게임 이름", "목표 해상도와 FPS"], "example": "예) 로스트아크 QHD 144fps, 배그 FHD 144",
     "questions": [
         {"type": "titles", "label": "게임 이름", "multi": True, "options": "game", "extra": "그 밖의 게임 이름 (Enter로 추가)"},
         {"type": "res", "label": "목표 해상도", "options": [["FHD (1080p)", "FHD"], ["QHD (1440p)", "QHD"], ["4K", "4K"]]},
         {"type": "fps", "label": "목표 FPS", "options": [["60", "60"], ["144", "144"], ["240 이상", "240"]]}]},
    {"id": "3d", "label": "3D 툴", "generic": "use-3d",
     "asks": ["툴 이름", "모델링·렌더링 여부", "씬 규모"], "example": "예) 블렌더 렌더링 위주, 큰 씬",
     "questions": [
         {"type": "names", "label": "툴 이름", "multi": True, "options": [[n, n] for n in ("Blender", "Maya", "3ds Max", "Cinema 4D", "Unreal Engine", "ZBrush")],
          "extra": "그 밖의 툴 (Enter로 추가)"},
         {"type": "note", "label": "모델링·렌더링", "multi": True, "options": [["모델링", "모델링"], ["렌더링", "렌더링"]]},
         {"type": "heavy", "label": "씬 규모", "options": [["작은 씬", "small"], ["보통", "mid"], ["큰 씬", "big"]]}]},
    {"id": "ai", "label": "로컬 AI", "generic": "use-ai",
     "asks": ["모델 이름과 크기", "생성·추론 작업"], "example": "예) Stable Diffusion XL 이미지 생성, 라마 13B 추론",
     "questions": [
         {"type": "titles", "label": "모델 이름과 크기", "multi": True, "options": "ai", "extra": "그 밖의 모델 이름 (Enter로 추가)"},
         {"type": "note", "label": "생성·추론 작업", "multi": True, "options": [["이미지 생성", "이미지 생성"], ["글 추론", "글 추론"], ["영상 생성", "영상 생성"]]}]},
    {"id": "design", "label": "디자인", "generic": "use-design",
     "asks": ["툴 이름", "파일 크기", "동시 실행 앱"], "example": "예) 포토샵, 큰 PSD, 일러스트레이터 같이",
     "questions": [
         {"type": "names", "label": "툴 이름", "multi": True, "options": [[n, n] for n in ("Photoshop", "Illustrator", "Figma", "InDesign", "Lightroom")],
          "extra": "그 밖의 툴 (Enter로 추가)"},
         {"type": "heavy", "label": "파일 크기", "options": [["작은 파일", "small"], ["보통", "mid"], ["큰 파일", "big"]]},
         {"type": "heavy", "label": "동시 실행 앱", "options": [["1~2개", "few"], ["여러 개", "many"]]}]},
    {"id": "video", "label": "영상 편집", "generic": "use-video",
     "asks": ["툴 이름", "영상 해상도", "합성 여부"], "example": "예) 프리미어 4K, 애프터 이펙트 합성",
     "questions": [
         {"type": "names", "label": "툴 이름", "multi": True, "options": [[n, n] for n in ("Premiere Pro", "DaVinci Resolve", "After Effects", "VEGAS Pro", "CapCut")],
          "extra": "그 밖의 툴 (Enter로 추가)"},
         {"type": "res", "label": "영상 해상도", "options": [["FHD (1080p)", "FHD"], ["QHD (1440p)", "QHD"], ["4K", "4K"]]},
         {"type": "heavy", "label": "합성 여부", "options": [["컷 편집 위주", "cut"], ["합성 있음", "big"]]}]},
    {"id": "misc", "label": "기타", "generic": "use-misc",
     "asks": ["프로그램 이름", "가장 무거운 작업"], "example": "예) 캐드, 대용량 엑셀",
     "questions": [
         {"type": "names", "label": "프로그램 이름", "multi": True, "options": [], "extra": "프로그램 이름 (Enter로 추가)"},
         {"type": "heavy", "label": "가장 무거운 작업의 무게", "options": [["가벼움", "small"], ["보통", "mid"], ["아주 무거움", "big"]]}]},
]
USE_BY_ID = {u["id"]: u for u in USES}
GENERIC_IDS = {u["generic"] for u in USES}


def read_answers(use_id, ctx, prefix=""):
    """질문 카드의 답 -> (DB의 게임·AI id 목록, 찾아와야 할 이름 목록, 목표 {res,fps,heavy})"""
    u = USE_BY_ID[use_id]
    ids, names, target = [], [], {}

    def lst(k):
        v = ctx.get(k)
        return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []
    for i, q in enumerate(u["questions"]):
        val, extra = lst(f"{prefix}q{i}"), lst(f"{prefix}x{i}")
        t = q["type"]
        if t == "titles":
            ids += val
            names += extra
        elif t == "names":
            names += val + extra
        elif t == "res" and val and val[0] in ("FHD", "QHD", "4K"):
            target["res"] = val[0]
        elif t == "fps" and val and val[0].isdigit():
            target["fps"] = int(val[0])
        elif t == "heavy" and any(v in ("big", "many") for v in val):
            target["heavy"] = True
    return ids, [n.strip()[:30] for n in names if n.strip()], target


_RES_ORDER = {"FHD": 0, "QHD": 1, "4K": 2}


def merge_targets(targets):
    """여러 용도의 목표를 하나로: 해상도·FPS는 가장 높은 값, 무거운 작업은 하나라도 있으면"""
    out = {}
    for t in targets:
        if t.get("res") and _RES_ORDER.get(t["res"], -1) > _RES_ORDER.get(out.get("res"), -1):
            out["res"] = t["res"]
        if t.get("fps"):
            out["fps"] = max(out.get("fps", 0), t["fps"])
        if t.get("heavy"):
            out["heavy"] = True
    return out
