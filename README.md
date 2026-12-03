# 스펙터미널 · SPEC TERMINAL

**말로 맞추는 PC·노트북 견적**

## 배포 주소

**[spec-terminal-m1jz.onrender.com](https://spec-terminal-m1jz.onrender.com/)**

무료 플랜이라 한동안 접속이 없었다면 첫 화면이 늦게 열릴 수 있어요. AI 무료 한도가 소진되면 규칙 기반의 간단 모드로 답합니다.

쓰려는 프로그램과 예산을 말하거나 입력하면, 용도에 맞는 노트북이나 조립 PC 구성을 추천하는 웹 앱입니다. 추천 결과를 카드, 비교표, 부품 선택 화면으로 보여주며, 인터페이스는 녹색 CRT 화면과 물리 키를 쓰던 레트로 터미널에서 가져왔습니다.

## 주요 기능

| 메뉴 | 할 수 있는 일 |
| --- | --- |
| 노트북 | 예산과 사용 조건으로 제품 후보를 추천받고, 용도 적합도와 주요 사양을 비교합니다. |
| PC | 게임, 3D, 로컬 AI, 디자인, 영상 편집 등 여러 용도를 선택하고 용도별 질문에 답합니다. 견적을 받거나 부품을 하나씩 골라 호환성을 확인할 수 있습니다. |
| 부품 가이드 | PC 부품의 역할과 선택 기준을 살펴봅니다. |
| 내 컴퓨터 | 현재 PC 사양을 저장하고, 필요할 때 추천 구성과 비교합니다. |

## 최신 변경사항

- PC 견적 답변 상단에 총액과 CPU·GPU·메모리 요약을 보여줍니다.
- 부품 상세는 기본으로 접혀 있습니다. 답변 안의 버튼이나 좌측 상단 고정 버튼으로 열 수 있으며, 부품을 바꾸면 구성과 합계가 갱신됩니다.
- 부품을 변경한 뒤 바뀐 항목과 총액 차이를 표시합니다.
- 메인 화면과 부품 상세의 CRT 스크롤바를 통일하고, 가격을 오른쪽으로 정렬했습니다. 반복되는 호환 칩과 본문 스캔라인을 줄였습니다.
- [Figma 견적 화면](https://www.figma.com/design/YxjVr7nEkJO163aZwyuul2/A2UI?node-id=52-1581)과 [견적 요약 컴포넌트](https://www.figma.com/design/YxjVr7nEkJO163aZwyuul2/A2UI?node-id=124-1757)에 반영했습니다.

## 구현

- **A2UI** · 서버가 `createSurface`, `updateComponents`, `updateDataModel` 메시지를 보내면 브라우저가 [커스텀 카탈로그](catalog/laptop_catalog.json)를 바탕으로 화면을 렌더링합니다.
- **RAG** · [검색 모듈](app/rag.py)이 Gemini 임베딩을 사용해 추천에 필요한 카탈로그 항목을 찾습니다.
- **VUI** · 브라우저의 음성 인식으로 입력하고, 음성 합성으로 답변을 읽을 수 있습니다. 텍스트로도 이용할 수 있습니다.
- **부품 검증** · [호환성 모듈](app/compat.py)이 소켓, 메모리, 폼팩터, GPU 길이, 전원 등 조립 조건을 확인합니다. 실제 판매처 가격 조회는 ReefAPI의 다나와 연동을 설정했을 때 사용할 수 있습니다.

## 로컬 실행

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# .env에 GEMINI_API_KEY를 입력합니다.
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

브라우저에서 [localhost:8000](http://localhost:8000)을 엽니다. 음성 인식은 지원 브라우저와 마이크 권한이 필요합니다. API 키와 설정 항목은 [환경 변수 예시](.env.example)를 참고하세요. 가격 비교를 사용하려면 [ReefAPI 대시보드](https://reefapi.com/dashboard)에서 키를 발급받아 서버의 `.env`에 `REEFAPI_KEY`로 설정하고 서버를 재시작하세요. [다나와 연동 문서](https://reefapi.com/docs/danawa)를 참고하세요.

저장소에 포함된 카탈로그 가격은 시연용 예시 데이터입니다. 실제 구매가나 재고는 판매처에서 확인하세요.

## Render 배포

1. [Render](https://dashboard.render.com)에서 **New > Blueprint**를 고르고 이 저장소를 연결합니다. 설정은 [render.yaml](render.yaml)을 씁니다.
2. `GEMINI_API_KEY`와 (가격 조회를 쓸 때만) `REEFAPI_KEY`를 입력합니다.
3. 배포가 끝나면 `https://<서비스 이름>.onrender.com` 주소로 접속합니다.

무료 플랜은 한동안 접속이 없으면 잠들어 첫 화면이 늦게 열립니다. 서버에 저장한 게임 조회 캐시와 가격 이력은 다시 배포하거나 재시작하면 사라집니다.

## 디자인과 테스트

- [피그마 최종 화면](https://www.figma.com/design/YxjVr7nEkJO163aZwyuul2/A2UI?node-id=52-940) · [피그마 컴포넌트](https://www.figma.com/design/YxjVr7nEkJO163aZwyuul2/A2UI?node-id=52-2186)
- [디자인 명세](docs/DESIGN.md) · [제품 요구사항](docs/PRD.md)

```powershell
.\.venv\Scripts\python.exe tests\test_core.py
```
