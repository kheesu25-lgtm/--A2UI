"""실제 Gemini 키로 대화 흐름을 점검한다 (수동 실행용). 사용: python tests/live_check.py"""
import json, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
from app import main

c = TestClient(main.app)
print("model:", main.MODEL, "| 임베딩 사용:", main.laptop_rag.emb is not None)


def show(title, r):
    comps = [x["component"] for m in r["messages"] if "updateComponents" in m for x in m["updateComponents"]["components"]]
    names = [x.get("name") for m in r["messages"] if "updateComponents" in m
             for x in m["updateComponents"]["components"] if x["component"] == "LaptopCard"]
    print(f"\n[{title}]\n speech: {r['speech']}\n 컴포넌트: {sorted(set(comps))}\n 추천: {names}\n profile: {r['state']['profile']}")


st = c.get("/api/welcome").json()["state"]
for msg in ["대학생인데 150만원 이하로 가벼운 노트북 추천해줘", "램이 뭐예요?", "영상편집 하는데 300만원 정도로 추천해줘"]:
    t = time.time()
    r = c.post("/api/chat", json={"message": msg, "state": st if "램" not in msg else st}).json()
    show(f"{msg} ({time.time() - t:.1f}s)", r)
    st = r["state"]
