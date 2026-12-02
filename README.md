# 말로 맞추는 노트북·PC 견적 (RAG + VUI + A2UI)

- **RAG**: Gemini 임베딩으로 노트북/부품 데이터 검색 (`app/rag.py`)
- **VUI**: 브라우저 음성 인식(STT)·음성 답변(TTS) (`static/app.js`)
- **A2UI v1.0**: 서버가 `createSurface / updateComponents / updateDataModel` 메시지로 화면을 설명하고, 클라이언트가 카탈로그 컴포넌트로 렌더링 (`app/a2ui.py`, `app/screens.py`, `catalog/laptop_catalog.json`)
- PC 조립: 호환성 검사(소켓·메모리·폼팩터·GPU 길이·파워)와 합계는 서버 함수(`app/compat.py`)가 계산

## 실행
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env      # .env에 GEMINI_API_KEY 입력
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
`http://localhost:8000` (Chrome/Edge). 음성 인식은 https 또는 localhost에서만 동작합니다.

## 테스트
```powershell
.\.venv\Scripts\python.exe tests\test_core.py
```

## 데이터
`data/laptops.json`, `data/parts.json`은 **데모용 가상 데이터**입니다. `data/make_sample.py`, `data/make_parts.py`를 참고해 실제 데이터로 교체하세요.

## 폴더 구조
- `app/` 서버 코드(main=진입점, screens=화면, pcfit·compat·mypc=PC 계산, rag=검색, prices=가격 비교 등)
- `static/` 화면(렌더러·CSS), `catalog/` A2UI 커스텀 카탈로그, `data/` 데이터, `docs/` PRD·디자인, `tests/` 테스트
