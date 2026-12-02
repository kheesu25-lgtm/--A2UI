"""PC 맞추기의 '용도별 질문': 먼저 용도를 하나 고르고, 용도마다 다른 세부 질문을 한다.
프로그램 이름·조건은 아래 질문에 맞춰 채팅 입력창으로 받는다."""

USES = [
    {"id": "game", "label": "게임", "generic": "use-game",
     "asks": ["게임 이름", "목표 해상도와 FPS"], "example": "예) 로스트아크 QHD 144fps, 배그 FHD 144"},
    {"id": "3d", "label": "3D 툴", "generic": "use-3d",
     "asks": ["툴 이름", "모델링·렌더링 여부", "씬 규모"], "example": "예) 블렌더 렌더링 위주, 큰 씬"},
    {"id": "ai", "label": "로컬 AI", "generic": "use-ai",
     "asks": ["모델 이름과 크기", "생성·추론 작업"], "example": "예) Stable Diffusion XL 이미지 생성, 라마 13B 추론"},
    {"id": "design", "label": "디자인", "generic": "use-design",
     "asks": ["툴 이름", "파일 크기", "동시 실행 앱"], "example": "예) 포토샵, 큰 PSD, 일러스트레이터 같이"},
    {"id": "video", "label": "영상 편집", "generic": "use-video",
     "asks": ["툴 이름", "영상 해상도", "합성 여부"], "example": "예) 프리미어 4K, 애프터 이펙트 합성"},
    {"id": "misc", "label": "기타", "generic": "use-misc",
     "asks": ["프로그램 이름", "가장 무거운 작업"], "example": "예) 캐드, 대용량 엑셀"},
]
USE_BY_ID = {u["id"]: u for u in USES}
GENERIC_IDS = {u["generic"] for u in USES}
