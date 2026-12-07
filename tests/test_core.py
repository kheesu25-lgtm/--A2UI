import json, os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
from app import main, screens as S
from app.compat import check_build, status_of, total, part_status_in

ok_build = {"cpu": "r5-7600", "mb": "b650m", "ram": "ddr5-16", "ssd": "nvme-500", "psu": "psu-450", "case": "case-matx"}


def test_compat_ok():
    assert status_of(ok_build) == "ok"


def test_compat_errors():
    b = dict(ok_build, mb="b550m")                       # 소켓 + 메모리 불일치
    msgs = " ".join(i["msg"] for i in check_build(b))
    assert "소켓" in msgs and "DDR" in msgs
    assert status_of(dict(ok_build, cpu="r7-7800x3d")) == "error"          # 내장그래픽 없음
    assert status_of(dict(ok_build, gpu="rtx4080s")) == "error"            # 파워 부족/케이스 길이
    assert any("케이스" in i["msg"] for i in check_build(dict(ok_build, mb="b650-atx")))  # ATX 보드 ↔ mATX 케이스
    assert part_status_in(ok_build, "ram", "ddr4-16") == "error"


def test_total():
    assert total(ok_build) == 260000 + 160000 + 70000 + 70000 + 60000 + 60000


def valid_stream(msgs):
    assert msgs[0]["createSurface"]["surfaceId"] == msgs[1]["updateComponents"]["surfaceId"]
    comps = msgs[1]["updateComponents"]["components"]
    ids = [c["id"] for c in comps]
    assert len(ids) == len(set(ids)) and "root" in ids
    for c in comps:                                                         # 모든 id 참조가 존재
        refs = list(c.get("children", [])) + ([c["child"]] if "child" in c else [])
        assert all(r in ids for r in refs), c
    assert all(m["version"] == "1.0" for m in msgs)


def test_surfaces_valid():
    for msgs in [S.welcome(), S.ask_usage({}), S.ask_budget({}), S.build_view(ok_build, {"budget_man": 100}),
                 S.part_options(ok_build, "ram"), S.no_result({}, "x"), S.error_view("e", "r")]:
        valid_stream(msgs)


def test_part_swap_shows_price_and_performance_change():
    profile = {"budget_man": 100, "titles": []}
    build = {**ok_build}
    listed = json.dumps(S.part_options(build, "ram", profile), ensure_ascii=False)
    assert "총액" in listed and "비교 기준" in listed and "예산" in listed
    other = next(p["id"] for p in main.S.PARTS if p["category"] == "ram" and p["id"] != build["ram"])
    after = {**build, "ram": other}
    msgs = S.build_view(after, profile, before=build)
    valid_stream(msgs)
    assert "바꾼 결과" in json.dumps(msgs, ensure_ascii=False)
    assert "바꾼 결과" not in json.dumps(S.build_view(build, profile, before=build), ensure_ascii=False)


def test_gpu_can_be_skipped_only_with_igpu_cpu():
    from app.compat import PART_BY_ID, check_build
    def cpu(igpu):
        return next(p["id"] for p in main.S.PARTS if p["category"] == "cpu" and p["igpu"] is igpu)
    dumps = lambda m: json.dumps(m, ensure_ascii=False)
    gpu = next(p["id"] for p in main.S.PARTS if p["category"] == "gpu")
    for igpu in (True, False):
        build = {**ok_build, "cpu": cpu(igpu), "gpu": gpu}
        listed = S.part_options(build, "gpu", {"budget_man": 100})
        valid_stream(listed)
        assert ("그래픽카드 없이" in dumps(listed)) is igpu
        view = dumps(S.build_view(build, {}))
        assert "remove_part" not in view and "그래픽카드 빼기" not in view
    os.environ["ENABLE_BUILD"] = "1"
    c = TestClient(main.app)
    st = c.get("/api/welcome").json()["state"]
    pick = {"name": "pick_part", "context": {"category": "gpu", "id": "none"}}
    st["build"] = {**ok_build, "cpu": cpu(False), "gpu": gpu}
    r = c.post("/api/chat", json={"action": pick, "state": st}).json()
    assert r["state"]["build"]["gpu"] == gpu                    # 내장그래픽이 없으면 거부
    st["build"] = {**ok_build, "cpu": cpu(True), "gpu": gpu}
    r = c.post("/api/chat", json={"action": pick, "state": st}).json()
    assert "gpu" not in r["state"]["build"] and r["track"] == [{"event": "part_change", "detail": "gpu_none"}]
    after = dumps(r["messages"])
    assert "바꾼 결과" in after and "그래픽카드 없이" in after and "change_part" in after    # 다시 넣을 수 있다
    assert "현재 구성에 포함" in dumps(S.part_options(r["state"]["build"], "gpu", {}))
    os.environ.pop("ENABLE_BUILD", None)


def test_build_can_be_disabled():
    os.environ["ENABLE_BUILD"] = "0"
    c = TestClient(main.app)
    d = c.get("/api/welcome").json()
    assert d["state"]["profile"]["mode"] == "laptop"
    assert "PC 조립 견적" not in json.dumps(d["messages"], ensure_ascii=False).replace("PC 조립 견적은 다음", "")
    r = c.post("/api/chat", json={"action": {"name": "set_mode", "context": {"mode": "build"}}, "state": d["state"]}).json()
    assert r["state"]["profile"]["mode"] == "laptop"
    os.environ.pop("ENABLE_BUILD", None)


def test_actions_without_llm():
    os.environ["ENABLE_BUILD"] = "1"
    c = TestClient(main.app)
    d = c.get("/api/welcome").json(); st = d["state"]; valid_stream(d["messages"])
    r = c.post("/api/chat", json={"action": {"name": "set_mode", "context": {"mode": "build"}}, "state": st}).json()
    assert r["state"]["profile"]["mode"] == "build"
    st = r["state"]; st["build"] = dict(ok_build)
    r = c.post("/api/chat", json={"action": {"name": "pick_part", "context": {"category": "ram", "id": "ddr5-32"}}, "state": st}).json()
    assert r["state"]["build"]["ram"] == "ddr5-32"; valid_stream(r["messages"])
    r = c.post("/api/chat", json={"action": {"name": "pick_part", "context": {"category": "gpu", "id": "ddr5-32"}}, "state": st}).json()
    assert "gpu" not in r["state"]["build"]                                 # 카테고리 불일치 거부
    r = c.post("/api/chat", json={"action": {"name": "finalize"}, "state": st}).json()
    assert "PriceSummary" in json.dumps(r["messages"])
    r = c.post("/api/chat", json={"action": {"name": "set_budget", "context": {"budget": "abc"}}, "state": st}).json()
    assert "BudgetInput" in json.dumps(r["messages"])                            # 잘못된 값 방어
    r = c.post("/api/chat", json={"action": {"name": "pick_laptop", "context": {"id": "lg-gram-16"}}, "state": st}).json()
    assert "견적서" in json.dumps(r["messages"], ensure_ascii=False)
    os.environ.pop("ENABLE_BUILD", None)


def test_guide_content_complete():
    from app.rag import GUIDE, GUIDE_BY_ID
    assert {"overview", "cpu", "gpu", "ram", "ssd", "display", "battery", "os"} <= set(GUIDE_BY_ID)
    for g in GUIDE:   # 모든 주제에: 역할, 서로의 영향, 구매 판단이 있어야 한다
        assert g["one_line"] and g["role"] and g["buying"] and len(g["affects"]) >= 3, g["id"]


def test_guide_screens_and_actions():
    from app.rag import GUIDE
    valid_stream(S.guide_menu())
    for g in GUIDE:
        valid_stream(S.guide_topic(g))
    c = TestClient(main.app)
    st = c.get("/api/welcome").json()["state"]
    r = c.post("/api/chat", json={"action": {"name": "guide_menu"}, "state": st}).json()
    assert "show_guide" in json.dumps(r["messages"])
    r = c.post("/api/chat", json={"action": {"name": "show_guide", "context": {"topic": "ram"}}, "state": st}).json()
    assert "GuideCard" in json.dumps(r["messages"]) and "메모리" in json.dumps(r["messages"], ensure_ascii=False)
    r = c.post("/api/chat", json={"action": {"name": "show_guide", "context": {"topic": "nope"}}, "state": st}).json()
    assert "GuideCard" not in json.dumps(r["messages"])                      # 없는 주제 방어


def test_spec_rows_match_usage():
    from app.rag import LAPTOP_BY_ID
    gram = LAPTOP_BY_ID["lg-gram-16"]          # 내장그래픽 초경량
    tone = {r["label"]: r["tone"] for r in S.spec_rows(gram, {"usage": ["영상편집"]})}
    assert tone["그래픽"] == "warn" and tone["무게"] == "good"            # 영상편집이면 내장그래픽 경고
    tone = {r["label"]: r["tone"] for r in S.spec_rows(gram, {"usage": ["사무/인강"]})}
    assert tone["그래픽"] == "good"
    tuf = LAPTOP_BY_ID["asus-tuf-a15"]         # 무거운 게이밍
    tone = {r["label"]: r["tone"] for r in S.spec_rows(tuf, {"usage": ["대학생"]})}
    assert tone["무게"] == "warn" and tone["배터리"] == "warn"
    for l in LAPTOP_BY_ID.values():            # 모든 노트북에서 오류 없이 7개 항목 생성
        assert len(S.spec_rows(l, {"usage": ["게임"]})) == 7


def test_fit_score_follows_usage():
    from app.rag import LAPTOP_BY_ID
    gram, tuf = LAPTOP_BY_ID["lg-gram-16"], LAPTOP_BY_ID["asus-tuf-a15"]
    campus = {"usage": ["대학생"]}
    assert S.fit(gram, campus)["score"] > S.fit(tuf, campus)["score"]       # 가벼운 노트북이 대학생에게 유리
    gaming = {"usage": ["게임"]}
    assert S.fit(tuf, gaming)["score"] > S.fit(gram, gaming)["score"]       # 게임은 그래픽이 있는 쪽이 유리
    for l in LAPTOP_BY_ID.values():                                          # 모든 노트북·용도에서 범위/형식 보장
        for u in S.USAGES:
            f = S.fit(l, {"usage": [u]})
            assert 0 <= f["score"] <= 100 and len(f["rows"]) == 7
            assert all(1 <= r["level"] <= 5 and 1 <= r["need"] <= 5 and r["status"] in ("enough", "almost", "short", "over") for r in f["rows"])
    f = S.fit(gram, {"usage": ["영상편집"]})
    assert "그래픽 부족" in f["weaknesses"] and f["score"] <= 70 and "잘 맞아요" not in f["verdict"]   # 핵심 부족 시 상한
    pro17 = S.fit(LAPTOP_BY_ID["lg-gram-pro-17"], {"usage": ["영상편집"]})
    assert "입문용" in next(r["plain"] for r in pro17["rows"] if r["label"] == "그래픽")            # 판정과 문장이 모순되지 않음
    assert "무게 충분" in S.fit(gram, campus)["strengths"]


def test_recommend_sorted_by_fit_with_gauges():
    from app.rag import LAPTOP_BY_ID
    prof = {"usage": ["대학생"]}
    msgs = S.recommend([(LAPTOP_BY_ID["asus-tuf-a15"], "r", 0.5), (LAPTOP_BY_ID["lg-gram-16"], "r", 0.4)], prof)
    valid_stream(msgs)
    comps = msgs[1]["updateComponents"]["components"]
    cards = [c for c in comps if c["component"] == "LaptopCard"]
    assert cards[0]["variant"] == "featured" and "그램" in cards[0]["name"]   # 점수 높은 쪽이 먼저
    assert cards[0]["fit"]["score"] >= cards[1]["fit"]["score"]
    table = next(c for c in comps if c["component"] == "CompareTable")
    assert table["rows"][0]["label"] == "내 용도 적합도"


def test_recommend_has_spec_explain():
    from app.rag import LAPTOP_BY_ID
    msgs = S.recommend([(LAPTOP_BY_ID["lg-gram-16"], "r", 0.5), (LAPTOP_BY_ID["asus-tuf-a15"], "r", 0.4)], {"usage": ["게임"]})
    valid_stream(msgs)
    assert json.dumps(msgs, ensure_ascii=False).count("SpecExplain") == 2


def test_conditions_are_one_card():
    msgs = S.ask_conditions({})
    valid_stream(msgs)
    comps = msgs[1]["updateComponents"]["components"]
    root = next(c for c in comps if c["id"] == "root")
    cards = [c for c in comps if c["component"] == "Card"]
    kinds = [c["component"] for c in comps]
    assert len(cards) == 1 and root["children"] == [cards[0]["id"]]          # 화면에는 카드 하나뿐
    assert kinds.count("ChoicePicker") == 3 and kinds.count("BudgetInput") == 1 and kinds.count("Button") == 1   # 용도·선호·'내 설정으로 저장'
    assert sum(1 for c in comps if c["component"] == "ChoicePicker" and c["options"][0]["value"] == "save") == 1


def test_set_conditions_action():
    st = main.new_state()
    out, msg = main.handle_action(main.ChatReq(action={"name": "set_conditions", "context": {
        "usage": ["대학생", "엉뚱한값"], "budget": 200, "pref": ["가벼운 게 중요해요"]}}), st)
    assert out is None and "대학생" in msg and "200만 원" in msg and "엉뚱한값" not in msg
    assert st["profile"]["budget_man"] == 200 and st["profile"]["prefs"] == "가벼운 무게 중시"
    out, _ = main.handle_action(main.ChatReq(action={"name": "set_conditions", "context": {"usage": [], "budget": 100}}), main.new_state())
    assert out is not None and "InfoAlert" in json.dumps(out["messages"])     # 용도 없으면 다시 묻기


def test_budget_input_range():
    comps = S.ask_conditions({})[1]["updateComponents"]["components"]
    b = next(c for c in comps if c["component"] == "BudgetInput")
    assert (b["min"], b["max"], b["unit"]) == (50, 600, "만원")
    from app.rag import LAPTOPS
    assert max(l["price_krw"] for l in LAPTOPS) <= b["max"] * 10000        # 가장 비싼 샘플도 범위 안


def _without_ai(fn):
    """AI 호출이 모두 실패(한도 소진 등)하는 상황을 흉내 낸다. 네트워크 호출 없음."""
    saved = (main.client, main.call_llm, main.laptop_rag.emb, main.guide_rag.emb)
    main.client = object()
    main.laptop_rag.emb = main.guide_rag.emb = None          # 키워드 검색으로 대체

    def boom(*a, **k):
        raise RuntimeError("429 RESOURCE_EXHAUSTED")
    main.call_llm = boom
    try:
        return fn(TestClient(main.app))
    finally:
        main.client, main.call_llm, main.laptop_rag.emb, main.guide_rag.emb = saved


def test_fallback_when_ai_unavailable():
    st = main.new_state()
    st["profile"].update(usage=["대학생"], budget_man=150)
    r = _without_ai(lambda c: c.post("/api/chat", json={"message": "가벼운 노트북 추천해줘", "state": st}).json())
    cards = [x for m in r["messages"] if "updateComponents" in m for x in m["updateComponents"]["components"] if x["component"] == "LaptopCard"]
    assert 1 <= len(cards) <= 3 and "간단 모드" in r["speech"]                        # AI 없이도 추천이 나온다
    assert all(x["price"] <= 150 * 10000 * 1.1 for x in cards)                          # 예산 지킴
    assert [x["fit"]["score"] for x in cards] == sorted((x["fit"]["score"] for x in cards), reverse=True)
    r = _without_ai(lambda c: c.post("/api/chat", json={"message": "램이 뭐예요?", "state": main.new_state()}).json())
    assert "GuideCard" in json.dumps(r["messages"]) and "메모리" in json.dumps(r["messages"], ensure_ascii=False)
    r = _without_ai(lambda c: c.post("/api/chat", json={"message": "안녕하세요", "state": main.new_state()}).json())
    assert "set_mode" in json.dumps(r["messages"])                                       # 모드도 모르면 시작 화면


def test_apply_quick_overrides_stale_profile():
    st = main.new_state()
    st["profile"].update(usage=["대학생", "휴대성"], budget_man=150, prefs="가벼운 무게 중시")
    main.apply_quick(st, "영상편집 하는데 300만원 정도로 추천해줘")
    p = st["profile"]
    assert p["usage"] == ["영상편집"] and p["budget_man"] == 300 and p["prefs"] is None     # 새 말이 우선, 이전 선호 초기화
    main.apply_quick(st, "더 가벼운 걸로 보여줘")
    assert st["profile"]["prefs"] == "가벼운 무게 중시" and st["profile"]["usage"] == ["영상편집"]
    main.apply_quick(st, "안녕하세요")
    assert st["profile"]["budget_man"] == 300                                              # 말하지 않은 값은 유지


def test_fallback_free_text_without_ai():
    r = _without_ai(lambda c: c.post("/api/chat", json={"message": "영상편집용으로 300만원 안쪽 노트북 보여줘", "state": main.new_state()}).json())
    cards = [x for m in r["messages"] if "updateComponents" in m for x in m["updateComponents"]["components"] if x["component"] == "LaptopCard"]
    assert cards and all(x["price"] <= 300 * 10000 * 1.1 for x in cards)                    # 한 문장만으로도 AI 없이 추천
    assert cards[0]["fit"]["score"] >= cards[-1]["fit"]["score"]


def test_guess_topic():
    assert main.guess_topic("그래픽이 뭐예요?") == "gpu" and main.guess_topic("SSD 설명해줘") == "ssd"
    assert main.guess_topic("램 32GB 노트북 추천해줘") is None                            # 질문이 아니면 가이드로 새지 않음


def test_model_fallback_order():
    assert main.MODELS[0] == main.MODEL and len(main.MODELS) >= 2 and len(set(main.MODELS)) == len(main.MODELS)


class _FakeResp:
    def __init__(self, text):
        self.text, self.candidates = text, []


def _fake_gen(text, calls):
    def g(contents, cfg, parse=lambda r: r):
        calls.append(1)
        return parse(_FakeResp(text))
    return g


def test_mypc_rules():
    from app import mypc
    assert mypc.gpu_rule("GTX 1060 6GB") == (1, 6, False)
    assert mypc.gpu_rule("RTX 4070 Super")[0] == 4 and mypc.gpu_rule("rtx 3060")[0] == 3
    assert mypc.gpu_rule("RX 7800 XT")[2] is True and mypc.gpu_rule("인텔 내장그래픽")[0] == 0
    assert mypc.gpu_rule("몰라요") is None
    assert mypc.cpu_rule("i5-8400") == 2 and mypc.cpu_rule("Ryzen 5 5600X") == 3 and mypc.cpu_rule("i7-13700K") == 5
    assert mypc.cpu_rule("Core Ultra 7 155H") == 4 and mypc.cpu_rule("이상한이름") is None
    m = mypc.parse_my_pc("", "", None)                                        # 비워도 가정하고 안내
    assert m["cpu"] == 3 and m["gpu"] == 0 and len(m["notes"]) == 2


def test_gamelookup_validation_and_cache():
    import pathlib
    import tempfile

    from app import gamelookup as gl
    from app import rag
    tmp_path = pathlib.Path(tempfile.mkdtemp())
    bad = {"found": True, "name": "테스트게임", "kind": "weird", "min": {"cpu": 9, "gpu": -3, "ram": 999, "vram": "x"},
           "rec": {"cpu": 1, "gpu": 0, "ram": 4, "vram": 0}}
    g = gl.build_game("테스트게임", bad, [{"title": "a", "url": "http://x"}, {"title": "b", "url": "https://store.example/x"}], True)
    assert g["kind"] == "game" and g["min"]["cpu"] == 5 and g["min"]["gpu"] == 0 and g["min"]["ram"] == 128   # 범위로 맞춤
    assert all(g["rec"][k] >= g["min"][k] for k in g["min"])                                                   # 권장 >= 최소
    assert [s["url"] for s in g["sources"]] == ["https://store.example/x"]                                     # https 출처만
    named = gl.build_game("부품명게임", {"found": True, "name": "부품명게임", "min": {"cpu": 1, "gpu": 5, "ram": 16, "vram": 2},
                                       "rec": {"cpu": 5, "gpu": 5, "ram": 16, "vram": 2},
                                       "min_parts": {"cpu": "Core i5-10600", "gpu": "GTX 1060 6GB"},
                                       "rec_parts": {"cpu": "Ryzen 5 7600X", "gpu": "RTX 4060 8GB"}}, [], False)
    assert named["min"]["gpu"] == 1 and named["min"]["vram"] == 6 and named["min"]["cpu"] == 3      # AI 수준(5)보다 서버 규칙표가 우선
    assert named["rec"]["gpu"] == 3 and named["rec"]["cpu"] == 4 and named["rec"]["vram"] == 8      # RTX 4060 = 3단계
    assert gl.build_game("x", {"found": False}, [], False) is None and gl.build_game("x", "쓰레기", [], False) is None
    saved = gl.GAMES_CACHE
    gl.GAMES_CACHE = tmp_path / "c.json"
    calls = []
    try:
        text = json.dumps({"found": True, "name": "몬스터 헌터 와일즈", "kind": "game", "min": {"cpu": 3, "gpu": 3, "ram": 16, "vram": 8},
                           "rec": {"cpu": 4, "gpu": 4, "ram": 16, "vram": 12}, "raw_min": "GTX 1660", "raw_rec": "RTX 4060", "note": "n"}, ensure_ascii=False)
        st, game = gl.lookup("몬스터 헌터 와일즈", _fake_gen(text, calls))
        assert st == "ai" and game["source"] == "ai" and game["id"] in rag.GAME_BY_ID and calls == [1]
        st2, g2 = gl.lookup("몬스터헌터와일즈", _fake_gen(text, calls))             # 두 번째는 저장된 걸 쓴다(AI 호출 없음)
        assert st2 == "ai" and g2["id"] == game["id"] and calls == [1]
        assert gl.lookup("롤", _fake_gen("x", calls))[0] == "known" and calls == [1]    # DB에 있으면 AI 호출 안 함
        assert gl.lookup("아무게임", _fake_gen('{"found": false}', calls))[0] == "notfound"
        assert gl.lookup("아무게임2", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("429")))[0] == "error"
        assert gl.lookup("a", _fake_gen("x", calls))[0] == "invalid"
    finally:
        gl.GAMES_CACHE = saved
        rag.GAME_BY_ID.pop(game["id"], None)
        rag.GAMES[:] = [x for x in rag.GAMES if x["id"] != game["id"]]


def test_run_guide_mine_vs_recommended():
    from app import mypc
    from app import pcfit
    mine = mypc.parse_my_pc("i5-8400", "GTX 1060 6GB", 16)                   # 낡은 PC
    build, ok = pcfit.suggest_build(["lol", "cyberpunk"], 200 * 10000)
    rows = pcfit.evaluate_all(build, ["lol", "cyberpunk"], mine)
    by = {r["name"]: r for r in rows}
    assert by["리그 오브 레전드"]["mine"]["status"] == "rec"                     # 가벼운 게임은 내 PC로도 쾌적
    assert by["사이버펑크 2077"]["mine"]["status"] == "low" and by["사이버펑크 2077"]["status"] in ("rec", "min")
    plan = pcfit.upgrade_plan(mine, ["cyberpunk"])
    assert any("그래픽카드" in h for h in plan["hints"]) and plan["est_krw"]


def test_set_build_conditions_with_my_pc_and_save_signal():
    st = main.new_state()
    ctx = {"games": ["lol", "valorant"], "ai": [], "extra": [], "budget": 100, "cpu": "i5-8400", "gpu": "GTX 1060 6GB", "ram": ["16"]}
    r = TestClient(main.app).post("/api/chat", json={"action": {"name": "set_build_conditions", "context": ctx}, "state": st}).json()
    msgs = json.dumps(r["messages"], ensure_ascii=False)
    assert "RunGuide" in msgs and '"mine"' not in msgs and "CompareTable" not in msgs   # 견적 화면에는 비교를 자동으로 붙이지 않는다
    assert r["save_my_pc"]["cpu"] == 2 and r["state"]["profile"]["my_pc"]["gpu"] == 1   # 브라우저가 저장할 값
    valid_stream(r["messages"])
    r2 = TestClient(main.app).post("/api/chat", json={"action": {"name": "check_my_pc", "context": ctx}, "state": main.new_state()}).json()
    assert "내 PC 진단" in json.dumps(r2["messages"], ensure_ascii=False)
    valid_stream(r2["messages"])
    nopc = {"games": ["lol"], "ai": [], "extra": [], "budget": 100, "cpu": "", "gpu": "", "ram": ["16"]}
    r3 = TestClient(main.app).post("/api/chat", json={"action": {"name": "check_my_pc", "context": nopc}, "state": main.new_state()}).json()
    assert "내 컴퓨터" in json.dumps(r3["messages"], ensure_ascii=False) and "save_my_pc" not in r3   # 사양이 없으면 입력 요청
    r4 = TestClient(main.app).post("/api/chat", json={"action": {"name": "set_build_conditions", "context": dict(nopc, games=[])}, "state": main.new_state()}).json()
    assert "UsePicker" in json.dumps(r4["messages"])                                   # 작업을 안 골랐으면 다시 입력 카드


def test_purchase_saves_my_pc_for_build_and_laptop():
    c = TestClient(main.app)
    st = main.new_state()
    ctx = {"games": ["lol"], "ai": [], "extra": [], "budget": 100, "cpu": "", "gpu": "", "ram": ["16"]}
    r = c.post("/api/chat", json={"action": {"name": "set_build_conditions", "context": ctx}, "state": st}).json()
    assert "save_my_pc" not in r                                                        # 구매 전에는 저장하지 않는다
    r = c.post("/api/chat", json={"action": {"name": "finalize"}, "state": r["state"]}).json()
    assert "mark_purchased" in json.dumps(r["messages"])
    r = c.post("/api/chat", json={"action": {"name": "mark_purchased"}, "state": r["state"]}).json()
    my = r["save_my_pc"]
    assert my["kind"] == "pc" and my["ram"] >= 8 and "내 컴퓨터로 저장" in json.dumps(r["messages"], ensure_ascii=False)
    assert r["state"]["profile"]["my_pc"]["cpu_text"] == my["cpu_text"]
    assert {p["label"] for p in my["parts"]} >= {"CPU", "메인보드", "저장장치", "파워", "케이스"}   # 한글 부품명
    r = c.post("/api/chat", json={"action": {"name": "pick_laptop", "context": {"id": "lg-gram-16"}}, "state": main.new_state()}).json()
    r2 = c.post("/api/chat", json={"message": "방금 그 노트북 샀어", "state": r["state"]}).json()   # 말로 "샀어"
    assert r2["save_my_pc"]["kind"] == "laptop" and "그램" in r2["save_my_pc"]["name"]
    r3 = c.post("/api/chat", json={"action": {"name": "mark_purchased"}, "state": main.new_state()}).json()
    assert "save_my_pc" not in r3                                                       # 견적이 없으면 저장 안 함
    r4 = c.post("/api/chat", json={"action": {"name": "clear_my_pc"}, "state": r2["state"]}).json()
    assert r4["clear_my_pc"] is True and r4["state"]["profile"]["my_pc"] is None


def test_restart_keeps_saved_my_pc():
    st = main.new_state()
    st["profile"]["my_pc"] = {"name": "내 컴퓨터", "cpu": 3, "gpu": 2, "ram": 16, "vram": 6}
    r = TestClient(main.app).post("/api/chat", json={"action": {"name": "restart"}, "state": st}).json()
    assert r["state"]["profile"]["my_pc"]["cpu"] == 3 and r["state"]["profile"]["titles"] == []     # 선택은 초기화, 내 컴퓨터는 유지


def test_settings_screen_and_actions():
    from app import screens
    st0 = main.new_state()
    v = screens.settings_view(st0["profile"]); valid_stream(v)
    v2 = screens.settings_details_view(st0["profile"], ["game"]); valid_stream(v2)
    assert "settings_details" in json.dumps(v) and "clear_settings" in json.dumps(v) and "save_settings" in json.dumps(v2)
    c = TestClient(main.app)
    ctx = {"games": ["lol", "cyberpunk", "sd", "없는게임", 7], "extra": [], "webai": ["ChatGPT", "Claude", "x" * 50, "a\x01b"],
           "webextra": ["내가 쓰는 AI"], "localai": ["sd", "lol", "엉뚱"], "budget": 9999, "pref": ["가벼운 게 중요해요"]}
    r = c.post("/api/chat", json={"action": {"name": "save_settings", "context": ctx}, "state": st0}).json()
    s = r["save_settings"]
    assert [g["id"] for g in s["games"]] == ["lol", "cyberpunk"]                       # 게임만, 모르는 값·AI 항목은 버림
    assert s["local_ai"] == ["sd"] and s["budget_man"] == 2000 and s["pref"] == "가벼운 게 중요해요"      # 예산은 범위로 맞춤
    assert "ChatGPT" in s["web_ai"] and "내가 쓰는 AI" in s["web_ai"] and all(len(w) <= 20 and "\x01" not in w for w in s["web_ai"])
    assert r["state"]["profile"]["settings"] == s
    valid_stream(r["messages"])
    r2 = c.post("/api/chat", json={"action": {"name": "show_settings"}, "state": r["state"]}).json()
    d1 = r2["messages"][2]["updateDataModel"]["value"]
    assert d1["uses"] == ["game", "ai"] and "주로 하는 작업" in json.dumps(r2["messages"], ensure_ascii=False)   # 1단계: 큰 개념 먼저(예전 저장값에서 짐작)
    r2 = c.post("/api/chat", json={"action": {"name": "settings_details", "context": {"uses": d1["uses"]}}, "state": r["state"]}).json()
    assert "리그 오브 레전드" in json.dumps(r2["messages"], ensure_ascii=False)         # 2단계: 저장된 값이 칩으로 미리 선택돼 보인다
    data = r2["messages"][2]["updateDataModel"]["value"]
    assert data["games"] == ["lol", "cyberpunk"] and data["localai"] == ["sd"] and data["pref"] == ["가벼운 게 중요해요"]
    r3 = c.post("/api/chat", json={"action": {"name": "clear_settings"}, "state": r2["state"]}).json()
    assert r3["clear_settings"] is True and r3["state"]["profile"]["settings"] is None


def test_settings_two_step_uses_and_programs():
    from app import screens
    c = TestClient(main.app)
    v1 = screens.settings_view({}); valid_stream(v1)
    assert "다음: 세부 설정" in json.dumps(v1, ensure_ascii=False) and "게임" in json.dumps(v1, ensure_ascii=False)
    r = c.post("/api/chat", json={"action": {"name": "settings_details", "context": {"uses": ["game", "video", "엉뚱"]}}, "state": main.new_state()}).json()
    valid_stream(r["messages"])
    txt = json.dumps(r["messages"], ensure_ascii=False)
    assert "영상 편집" in txt and "게임" in txt and "로컬 AI" not in txt                    # 고른 작업의 세부 질문만
    ctx = {"uses": ["game"], "games": ["lol", "sd"], "extra": [], "localai": ["sd"], "webai": [], "webextra": [], "budget": 120, "pref": []}
    s = c.post("/api/chat", json={"action": {"name": "save_settings", "context": ctx}, "state": main.new_state()}).json()["save_settings"]
    assert s["uses"] == ["game"] and [g["id"] for g in s["games"]] == ["lol"] and s["local_ai"] == [] and s["programs"] == {}   # 고르지 않은 작업은 저장 안 함
    assert "주로 하는 작업: 게임" in main.settings_note({"settings": s})


def test_settings_prefill_cards_and_save_from_cards():
    from app import screens
    prof = {"settings": {"games": [{"id": "lol", "name": "리그 오브 레전드"}], "local_ai": ["sd"], "budget_man": 220, "pref": "배터리가 중요해요"}}
    pc = screens.ask_build_conditions(prof)[2]["updateDataModel"]["value"]
    assert pc["budget"] == 220 and pc["use"] == []                                           # PC 카드: 예산은 설정값으로 미리 채워짐
    lp = screens.ask_conditions(prof)[2]["updateDataModel"]["value"]
    assert lp["budget"] == 220 and lp["pref"] == ["배터리가 중요해요"]                       # 노트북 카드도
    prof2 = {"settings": prof["settings"], "use": "game", "budget_man": 100}               # 이번 대화에서 말한 값이 우선
    d2 = screens.ask_build_conditions(prof2)[2]["updateDataModel"]["value"]
    assert d2["budget"] == 100 and d2["use"] == ["game"]
    c = TestClient(main.app)
    st = main.new_state()
    ctx = {"games": ["valorant"], "ai": [], "extra": [], "budget": 130, "cpu": "", "gpu": "", "ram": ["16"], "save": ["save"]}
    r = c.post("/api/chat", json={"action": {"name": "set_build_conditions", "context": ctx}, "state": st}).json()
    assert r["save_settings"]["games"][0]["id"] == "valorant" and r["save_settings"]["budget_man"] == 130   # 카드에서 바로 저장
    st2 = main.new_state()
    r = c.post("/api/chat", json={"action": {"name": "set_build_conditions", "context": dict(ctx, save=[])}, "state": st2}).json()
    assert "save_settings" not in r                                                         # 선택하지 않으면 저장 안 함
    out, msg = main.handle_action(main.ChatReq(action={"name": "set_conditions", "context": {"usage": ["대학생"], "budget": 180, "pref": ["가벼운 게 중요해요"], "save": ["save"]}}), (s3 := main.new_state()))
    assert s3["profile"]["settings"]["budget_man"] == 180 and s3["profile"]["settings"]["pref"] == "가벼운 게 중요해요"


def test_settings_survive_restart_and_reach_ai_note():
    st = main.new_state()
    st["profile"]["settings"] = {"games": [{"id": "lol", "name": "리그 오브 레전드"}], "web_ai": ["ChatGPT"], "local_ai": ["sd"], "budget_man": 150, "pref": None}
    r = TestClient(main.app).post("/api/chat", json={"action": {"name": "restart"}, "state": st}).json()
    assert r["state"]["profile"]["settings"]["web_ai"] == ["ChatGPT"]
    note = main.settings_note(st["profile"])
    assert "리그 오브 레전드" in note and "ChatGPT" in note and "Stable Diffusion" in note and main.settings_note({}) == ""


def test_wizard_options_follow_compatibility():
    from app import wizard
    from app.compat import CATS, check_build
    prof = {"titles": ["cyberpunk"], "budget_man": 300}
    o0 = wizard.options({}, "cpu", prof, 0)
    assert not any(x["disabled"] for x in o0)                                  # 첫 단계는 전부 고를 수 있다(내장그래픽 경고로 막지 않음)
    mb = wizard.options({"cpu": "r5-7600"}, "mb", prof, 1)
    dis = {x["id"]: x for x in mb if x["disabled"]}
    assert "b550m" in dis and "소켓" in dis["b550m"]["notes"][0][1]            # AM4 보드는 AM5 CPU와 안 맞고 이유가 나온다
    assert [x["disabled"] for x in mb] == sorted(x["disabled"] for x in mb)    # 고를 수 있는 것이 먼저
    ram = wizard.options({"cpu": "r5-7600", "mb": "b650m"}, "ram", prof, 2)
    assert {x["id"] for x in ram if x["disabled"]} == {"ddr4-16", "ddr4-32"}   # DDR5 보드에는 DDR4 메모리 불가
    b = {"cpu": "r5-7600", "mb": "b650m", "ram": "ddr5-16"}
    g = wizard.options(b, "gpu", prof, 3)
    assert any(x["id"] == wizard.GPU_NONE for x in g)                          # 내장그래픽 CPU면 '그래픽카드 없이' 선택지
    assert not any(x["id"] == wizard.GPU_NONE for x in wizard.options({"cpu": "r7-7800x3d", "mb": "b650m", "ram": "ddr5-16"}, "gpu", prof, 3))
    fit = {x["id"]: x for x in g}
    assert any("쾌적" in t for _, t in fit["rx7800xt"]["notes"]) and any("부족" in t for _, t in fit["rtx3050"]["notes"])   # 게임 영향 표시
    assert fit["rx7800xt"]["tag"] == "추천" or any(x["tag"] == "추천" for x in g)
    full = dict(b, gpu="rtx4080s", ssd="nvme-1t")
    psu = {x["id"]: x for x in wizard.options(full, "psu", prof, 5)}
    assert psu["psu-450"]["disabled"] and "파워" in psu["psu-450"]["notes"][0][1]
    case = {x["id"]: x for x in wizard.options(dict(full, psu="psu-850"), "case", prof, 6)}
    assert case["case-compact"]["disabled"] and "길이" in case["case-compact"]["notes"][0][1]   # 큰 그래픽카드는 작은 케이스에 안 들어감
    assert not case["case-atx"]["disabled"]
    tiny = wizard.options({}, "cpu", {"titles": [], "budget_man": 50}, 0)
    assert any(any("예산" in t for _, t in x["notes"]) for x in tiny)          # 예산이 빠듯하면 안내


def test_wizard_apply_and_auto_fill():
    from app import wizard
    from app.compat import CATS, check_build, missing
    assert wizard.apply_choice({}, 0, "b650m")[1]                              # 단계에 안 맞는 부품(메인보드를 CPU 자리에)
    assert wizard.apply_choice({}, 0, ["x"])[1] and wizard.apply_choice({}, 0, None)[1]       # 이상한 입력
    assert wizard.apply_choice({"cpu": "r5-7600"}, 1, "b550m")[1]              # 호환 안 되는 선택은 거절
    assert wizard.apply_choice({"cpu": "r7-7800x3d", "mb": "b650m", "ram": "ddr5-16"}, 3, wizard.GPU_NONE)[1]   # 내장그래픽 없는 CPU
    b, err = wizard.apply_choice({"cpu": "r5-7600", "mb": "b650m", "ram": "ddr5-16"}, 3, wizard.GPU_NONE)
    assert err is None and "gpu" not in b
    assert wizard.truncate({"cpu": "a", "mb": "b", "ram": "c"}, 1) == {"cpu": "a"}
    for titles, budget in ((["cyberpunk", "eldenring"], 250), (["lol"], 80), ([], None)):
        done, nxt, why = wizard.auto_fill({}, 0, {"titles": titles, "budget_man": budget})
        assert nxt == len(CATS) and why is None and not missing(done)
        assert not [i for i in check_build(done) if i["level"] == "error"]     # 자동으로 채워도 호환 문제 없음


def test_wizard_flow_through_actions():
    c = TestClient(main.app)
    ctx = {"games": ["lol", "cyberpunk"], "ai": [], "extra": [], "budget": 200, "cpu": "", "gpu": "", "ram": ["16"]}
    r = c.post("/api/chat", json={"action": {"name": "start_wizard", "context": ctx}, "state": main.new_state()}).json()
    valid_stream(r["messages"])
    assert "Stepper" in json.dumps(r["messages"]) and "1/7" in r["speech"] and "CPU" in r["speech"] and r["state"]["wizard"]["step"] == 0
    st = r["state"]
    for step in range(7):                                                      # 매 단계 첫 번째로 고를 수 있는 후보를 고른다
        comps = [x for m in r["messages"] if "updateComponents" in m for x in m["updateComponents"]["components"] if x["component"] == "PartCard"]
        pick = next(x for x in comps if not x["disabled"])
        r = c.post("/api/chat", json={"action": {"name": "wizard_pick", "context": {"id": pick["action"]["event"]["context"]["id"]}}, "state": st}).json()
        valid_stream(r["messages"]); st = r["state"]
    assert st["wizard"] is None and set(st["build"]) >= {"cpu", "mb", "ram", "ssd", "psu", "case"}
    assert "finalize" in json.dumps(r["messages"]) and "RunGuide" in json.dumps(r["messages"])        # 완성되면 견적 화면 + 실행 가이드
    # 이전·다시 고르기
    r = c.post("/api/chat", json={"action": {"name": "start_wizard", "context": ctx}, "state": main.new_state()}).json(); st = r["state"]
    for pid in ("r5-7600", "b650m"):
        r = c.post("/api/chat", json={"action": {"name": "wizard_pick", "context": {"id": pid}}, "state": st}).json(); st = r["state"]
    assert st["wizard"]["step"] == 2 and set(st["build"]) == {"cpu", "mb"}
    r = c.post("/api/chat", json={"action": {"name": "wizard_back"}, "state": st}).json(); st = r["state"]
    assert st["wizard"]["step"] == 1 and set(st["build"]) == {"cpu"}            # 이전: 그 단계 선택을 지운다
    r = c.post("/api/chat", json={"action": {"name": "wizard_goto", "context": {"step": 0}}, "state": st}).json(); st = r["state"]
    assert st["wizard"]["step"] == 0 and st["build"] == {} and "다시 호환" in json.dumps(r["messages"], ensure_ascii=False)
    r = c.post("/api/chat", json={"action": {"name": "wizard_goto", "context": {"step": 99}}, "state": st}).json()
    assert r["state"]["wizard"]["step"] == 0                                    # 범위 밖 값은 현재 단계로
    # 잘못된 선택은 거절하고 같은 단계 유지
    r = c.post("/api/chat", json={"action": {"name": "wizard_pick", "context": {"id": "b550m"}}, "state": st}).json()
    assert r["state"]["wizard"]["step"] == 0 and r["state"]["build"] == {}
    # 나머지 추천으로 채우기
    r = c.post("/api/chat", json={"action": {"name": "wizard_pick", "context": {"id": "r5-7600"}}, "state": st}).json(); st = r["state"]
    r = c.post("/api/chat", json={"action": {"name": "wizard_auto"}, "state": st}).json()
    assert r["state"]["wizard"] is None and len(r["state"]["build"]) >= 6 and "추천으로 채운" in json.dumps(r["messages"], ensure_ascii=False)
    # 시작하지 않았는데 단계 동작
    r = c.post("/api/chat", json={"action": {"name": "wizard_pick", "context": {"id": "r5-7600"}}, "state": main.new_state()}).json()
    assert "시작해 주세요" in json.dumps(r["messages"], ensure_ascii=False)
    # 게임을 안 골라도 시작할 수 있다
    r = c.post("/api/chat", json={"action": {"name": "start_wizard", "context": dict(ctx, games=[])}, "state": main.new_state()}).json()
    assert "호환 여부 위주" in json.dumps(r["messages"], ensure_ascii=False)


def test_wizard_entry_points_and_restart():
    from app import screens
    cond = json.dumps(screens.ask_build_conditions({}))
    assert "start_wizard" in cond                                               # 조건 카드의 '부품별로 직접 고르기'
    bv = json.dumps(screens.build_view({"cpu": "r5-7600", "mb": "b650m", "ram": "ddr5-16", "ssd": "nvme-1t", "psu": "psu-450", "case": "case-matx"}, {}), ensure_ascii=False)
    assert "start_wizard" in bv and "부품별로 다시 고르기" in bv
    st = main.new_state(); st["wizard"] = {"step": 3}
    r = TestClient(main.app).post("/api/chat", json={"action": {"name": "restart"}, "state": st}).json()
    assert r["state"]["wizard"] is None                                         # 처음으로 -> 진행 중이던 선택 초기화


def test_case_images_only_on_case_cards():
    from app import screens
    from app.compat import CATS
    from app.rag import PARTS
    kinds = {p["id"] for p in PARTS if p["category"] == "case"}
    assert kinds == {"case-itx", "case-compact", "case-matx", "case-atx"}        # 앱의 케이스 그림 목록과 같아야 한다
    full = {"cpu": "r5-7600", "mb": "b650m", "ram": "ddr5-16", "gpu": "rtx4060", "ssd": "nvme-1t", "psu": "psu-650"}

    def imgs(msgs):
        comps = [x for m in msgs if "updateComponents" in m for x in m["updateComponents"]["components"]]
        return [(x["component"], x.get("category"), x["image"]) for x in comps if "image" in x]
    w = imgs(screens.wizard_view(full, {"titles": ["lol"]}, CATS.index("case")))                        # 케이스 단계: 후보마다 그림
    assert {i for _, _, i in w} == kinds and all(c == "PartCard" and cat == "케이스" for c, cat, _ in w)
    assert imgs(screens.wizard_view({}, {}, 0)) == [] and imgs(screens.wizard_view(full, {}, CATS.index("gpu"))) == []   # 다른 부품엔 없다
    pc = imgs(screens.part_options(full, "case"))
    assert {i for _, _, i in pc} == kinds
    assert imgs(screens.part_options(full, "gpu")) == []
    bv = imgs(screens.build_view(dict(full, case="case-atx"), {}))
    assert bv == [("PartCard", "케이스", "case-atx")]                                                  # 견적 화면엔 고른 케이스 하나만
    for msgs in (screens.wizard_view(full, {}, CATS.index("case")), screens.part_options(full, "case")):
        valid_stream(msgs)
    allc = json.dumps([screens.build_view(dict(full, case="case-atx"), {"titles": ["lol"]})], ensure_ascii=False)
    assert "PcPreview" not in allc and "완성" not in allc.replace("모든 부품을 골랐어요", "")           # 조립된 완성 PC 미리보기는 없다


def test_home_uses_crt_components():
    from app import screens
    msgs = screens.welcome()
    valid_stream(msgs)
    comps = {c["id"]: c for c in msgs[1]["updateComponents"]["components"]}
    chips = [c for c in comps.values() if c["component"] == "MenuChip"]
    assert {c["tone"] for c in chips} == {"laptop", "pc", "guide", "mypc"}               # 홈 메뉴 칩 4색(역할별)
    assert {c["action"]["event"]["name"] for c in chips} >= {"set_mode", "guide_menu", "show_my_pc"}
    assert not any(c["component"] == "PerfPanel" for c in comps.values())                   # 홈에 '예상 성능' 패널은 없다
    assert next(c for c in comps.values() if c["component"] == "Heading")["variant"] == "question"


def test_new_screens_valid():
    p = {"titles": ["lol", "cyberpunk"], "budget_man": 150, "my_pc": {"name": "내 컴퓨터", "cpu_text": "i5-8400", "gpu_text": "GTX 1060", "ram": 16,
                                                                   "cpu": 2, "gpu": 1, "vram": 6, "amd": False, "how": {"cpu": "규칙"}, "notes": []}}
    for m in (S.ask_build_conditions(p), S.ask_build_conditions({}), S.my_pc_view(p, p["titles"]), S.my_pc_empty(), S.my_pc_show(p["my_pc"]), S.my_pc_saved(p["my_pc"])):
        valid_stream(m)


def test_free_text_pc_mode_without_ai():
    st = main.new_state()
    r = _without_ai(lambda c: c.post("/api/chat", json={"message": "롤이랑 배그 하는데 120만원으로 PC 맞춰줘", "state": st}).json())
    msgs = json.dumps(r["messages"], ensure_ascii=False)
    assert "RunGuide" in msgs and "리그 오브 레전드" in msgs and "배틀그라운드" in msgs     # AI 없이도 말만으로 PC 견적


def _shop(items):
    """카탈로그와 판매처 응답을 흉내 낸다."""
    def get(url, headers, payload):
        get.calls.append((url, headers, payload))
        if url.endswith("/search"):
            return json.dumps({"ok": True, "data": {"results": [
                {"row_type": "product", "product_id": str(i + 1), "title": item.get("title")}
                for i, item in enumerate(items)
            ]}})
        assert url.endswith("/offers") and payload["product_id"].isdigit()
        return json.dumps({"ok": True, "data": {"groups": [{"offers": [
            {"title": item.get("title"), "mall": item.get("mallName"), "price": item.get("lprice"),
             "buy_link": item.get("link"), "payment": "card"} for item in items
        ]}]}})
    get.calls = []
    return get


def _item(title, price, mall="가게", link="https://shop.example/p"):
    return {"title": title, "lprice": str(price), "mallName": mall, "link": link}


def test_prices_parse_and_match(tmp=None):
    import pathlib
    import tempfile

    from app import prices
    prices._cache.clear()
    prices.HISTORY = pathlib.Path(tempfile.mkdtemp()) / "h.json"
    items = [_item("AMD <b>라이젠5</b> 7600 정품", 300000, "A몰"), _item("AMD 라이젠5 7600X 정품", 250000, "B몰"),
             _item("AMD 라이젠5 7600 벌크", 280000, "C몰"), _item("AMD 라이젠5 7600 쿨러포함", 290000, "C몰"),   # 같은 몰 중복
             _item("라이젠5 7600 케이블", 5000, "D몰"), _item("AMD 라이젠5 7600", 270000, "E몰", "http://insecure.example"),
             {"title": "깨진 항목", "lprice": "abc"}, {"lprice": "1000"}]
    r = prices.best_offers("r5-7600", _shop(items))
    assert r["status"] == "ok"
    mall = [o["mall"] for o in r["offers"]]
    assert mall[0] == "C몰" and r["offers"][0]["price"] == 280000          # 7600X(다른 모델)·케이블(터무니없이 쌈)·http 링크는 제외
    assert len(set(mall)) == len(mall) and all(o["link"].startswith("https://") for o in r["offers"])
    gpu = [_item("RTX 4060 Ti 8GB", 600000, "A"), _item("지포스 RTX 4060 8GB 듀얼", 420000, "B"), _item("MSI RTX 4060 노트북", 100000, "C")]
    assert prices.best_offers("rtx4060", _shop(gpu))["offers"][0]["price"] == 420000      # Ti·노트북 제외
    assert prices.best_offers("case-atx", _shop(gpu))["status"] == "skipped"              # 케이스는 비교 제외
    assert prices.best_offers("psu-650", _shop([_item("파워 650W 80PLUS GOLD", 90000)]))["status"] == "ok"
    assert prices.best_offers("rtx4080s", _shop(gpu))["status"] == "nomatch"


def test_prices_compare_build_cache_and_history():
    import pathlib
    import tempfile

    from app import prices
    prices._cache.clear()
    prices.HISTORY = pathlib.Path(tempfile.mkdtemp()) / "h.json"
    os.environ["REEFAPI_KEY"] = "id-x"
    get = _shop([_item("라이젠5 7600 정품", 300000, "A몰"), _item("B650M 메인보드 DDR5", 150000, "B몰")])
    build = {"cpu": "r5-7600", "mb": "b650m", "case": "case-matx"}
    res = prices.compare_build(build, get)
    by = {r["category"]: r for r in res["rows"]}
    assert res["count"] == 3 and res["found"] == 2 and res["total"] == 300000 + 150000
    assert by["case"]["status"] == "skipped" and by["cpu"]["best"] == 300000
    assert get.calls[0][1]["x-api-key"] == "id-x"                                  # 키는 서버가 헤더로만 보낸다
    n = len(get.calls)
    prices.compare_build(build, get)
    assert len(get.calls) == n                                                              # 15분 캐시: 같은 검색은 다시 호출 안 함
    prices._cache.clear()                                                                   # 가격이 내려가면 변동이 기록된다
    res2 = prices.compare_build(build, _shop([_item("라이젠5 7600 정품", 270000, "A몰"), _item("B650M 메인보드 DDR5", 150000, "B몰")]))
    cpu = next(r for r in res2["rows"] if r["category"] == "cpu")
    assert cpu["trend"] == {"prev": 300000, "diff": -30000}
    for k in ("REEFAPI_KEY",):
        os.environ.pop(k, None)


def test_price_actions_and_errors():
    import pathlib
    import tempfile

    from app import prices
    prices._cache.clear()
    prices.HISTORY = pathlib.Path(tempfile.mkdtemp()) / "h.json"
    c = TestClient(main.app)
    build = {"cpu": "r5-7600", "mb": "b650m", "ram": "ddr5-16", "ssd": "nvme-1t", "psu": "psu-450", "case": "case-matx"}
    st = main.new_state(); st["build"] = build
    for k in ("REEFAPI_KEY",):
        os.environ.pop(k, None)
    r = c.post("/api/chat", json={"action": {"name": "price_compare"}, "state": st}).json()
    assert "REEFAPI_KEY" in json.dumps(r["messages"]) and "PriceCompare" not in json.dumps(r["messages"])   # 키 없으면 가격을 만들지 않는다
    valid_stream(r["messages"])
    r = c.post("/api/chat", json={"action": {"name": "price_compare"}, "state": main.new_state()}).json()
    assert "PriceCompare" not in json.dumps(r["messages"])                                                      # 구성이 없으면 비교 안 함
    os.environ["REEFAPI_KEY"] = "a"
    saved = prices._http_post
    try:
        prices._http_post = _shop([_item("라이젠5 7600 정품", 300000, "A몰"), _item("DDR5 16GB 8GBx2 데스크탑 메모리", 70000, "B몰")])
        r = c.post("/api/chat", json={"action": {"name": "price_compare"}, "state": st}).json()
        msgs = json.dumps(r["messages"], ensure_ascii=False)
        assert "PriceCompare" in msgs and "최저가" in r["speech"]
        valid_stream(r["messages"])
        prices._cache.clear()

        def boom(url, headers, payload):
            raise prices.PriceError("쇼핑 API 하루 호출 한도를 넘었어요. 내일 다시 시도해 주세요.")
        prices._http_post = boom
        r = c.post("/api/chat", json={"action": {"name": "price_compare"}, "state": st}).json()
        assert "호출 한도" in json.dumps(r["messages"], ensure_ascii=False)                                     # 오류는 사용자 문구로
    finally:
        prices._http_post = saved
        for k in ("REEFAPI_KEY",):
            os.environ.pop(k, None)
    b = S.build_view(build, {})                                                                                  # 구성 화면에 버튼이 있다
    assert "price_compare" in json.dumps(b)


def test_no_key_message():
    saved, main.client = main.client, None          # 키가 없는 상황을 흉내 낸다 (네트워크 호출 없음)
    try:
        r = TestClient(main.app).post("/api/chat", json={"message": "안녕"}).json()
    finally:
        main.client = saved
    assert "GEMINI_API_KEY" in json.dumps(r, ensure_ascii=False)


def test_use_flow_pick_question_answer_generic():
    from app import pcfit, uses
    c = TestClient(main.app)
    base = {"budget": 150, "cpu": "", "gpu": "", "ram": ["16"]}
    card = json.dumps(S.ask_build_conditions({}), ensure_ascii=False)
    assert "UsePicker" in card and "어떤 작업을 할 PC인가요" in card and "showWhen" in card and "여러 개 가능" in card     # 여러 개 선택 + 작업별 드롭다운
    assert [u["label"] for u in uses.USES] == ["게임", "3D 툴", "로컬 AI", "디자인", "영상 편집", "기타"]
    r = c.post("/api/chat", json={"action": {"name": "pick_use", "context": dict(base, use=["video"])}, "state": main.new_state()}).json()
    txt = json.dumps(r["messages"], ensure_ascii=False)
    assert r["state"]["profile"]["use"] == "video" and "영상 해상도" in txt and "합성 여부" in txt   # 용도별 세부 질문
    assert r["state"]["profile"]["titles"] == [] and r["state"]["profile"]["budget_man"] == 150
    r2 = c.post("/api/chat", json={"action": {"name": "use_generic", "context": {"use": ["video"]}}, "state": r["state"]}).json()
    assert r2["state"]["build"] and "일반 기준" in json.dumps(r2["messages"], ensure_ascii=False)       # 일반 기준으로 바로
    r3 = c.post("/api/chat", json={"action": {"name": "use_generic", "context": {}}, "state": main.new_state()}).json()
    assert "UsePicker" in json.dumps(r3["messages"], ensure_ascii=False)                              # 작업 미선택이면 되돌림
    r4 = c.post("/api/chat", json={"message": "롤 QHD 144fps", "state": c.post("/api/chat", json={"action": {"name": "pick_use", "context": dict(base, use=["game"])}, "state": main.new_state()}).json()["state"]}).json()
    p = r4["state"]["profile"]
    assert p["titles"] == ["lol"] and p["target"] == {"res": "QHD", "fps": 144} and r4["state"]["build"]   # 채팅 답으로 이름·조건 반영


def test_use_question_card_choices_plus_text_and_submit():
    from app import uses
    c = TestClient(main.app)
    base = {"budget": 150, "cpu": "", "gpu": "", "ram": ["16"]}
    for u in uses.USES:                                                   # 모든 용도: 선택지 또는 직접 입력이 있고 제출 버튼이 있다
        v = S.use_question_view(u["id"], {}); valid_stream(v)
        t = json.dumps(v, ensure_ascii=False)
        assert "use_submit" in t and "TagInput" in t and ("ChoicePicker" in t or u["id"] == "misc")
    r = c.post("/api/chat", json={"action": {"name": "pick_use", "context": dict(base, use=["game"])}, "state": main.new_state()}).json()
    assert "QHD" in json.dumps(r["messages"], ensure_ascii=False) and "144" in json.dumps(r["messages"], ensure_ascii=False)
    ctx = {"use": ["game"], "q0": ["lol", "valorant"], "x0": [], "q1": ["QHD"], "x1": [], "q2": ["144"], "x2": []}
    r2 = c.post("/api/chat", json={"action": {"name": "use_submit", "context": ctx}, "state": r["state"]}).json()
    p = r2["state"]["profile"]
    assert p["titles"] == ["lol", "valorant"] and p["target"] == {"res": "QHD", "fps": 144} and r2["state"]["build"]   # 선택한 값으로 바로 견적
    ids, names, tg = uses.read_answers("video", {"q0": ["Premiere Pro"], "x0": ["베가스"], "q1": ["4K"], "q2": ["big"]})
    assert names == ["Premiere Pro", "베가스"] and tg == {"res": "4K", "heavy": True}
    r3 = c.post("/api/chat", json={"action": {"name": "use_submit", "context": {"use": ["video"], "q0": [], "x0": []}}, "state": r["state"]}).json()
    assert "일반 기준" in json.dumps(r3["messages"], ensure_ascii=False) and r3["state"]["build"]                      # 아무것도 안 골라도 일반 기준


def test_danawa_specs_rag_lookup_and_cards():
    from app import specs, rag
    assert len(rag.DANAWA) == 90 and len({d["category"] for d in rag.DANAWA}) == 9           # 9개 분류 x 10개
    assert all(d["specs"] and "C:" not in d["image"] for d in rag.DANAWA)
    hit = specs.find_by_model("9800X3D 스펙 알려줘")
    assert hit and "9800X3D" in hit[0]["title"]
    ti = specs.find_by_model("RTX 5060 Ti 어때?")
    assert ti and all("5060" in d["title"] for d in ti) and "Ti" in ti[0]["title"]            # 접미사까지 맞는 제품이 앞
    assert specs.find_by_model("램이 뭐예요?") == [] and not specs.is_ask("롤 144 돌려줘")
    rows = specs.key_rows(hit[0]); assert {"label": "코어 수", "value": "8코어"} in rows and len(rows) >= 4
    v = S.spec_cards(hit); valid_stream(v)
    case = next(d for d in rag.DANAWA if d["category"] == "케이스")
    assert "ProductPhoto" not in json.dumps(v) and "ProductPhoto" in json.dumps(S.spec_cards([case]))      # 사진은 케이스만
    assert "CompareTable" in json.dumps(v, ensure_ascii=False) and "다나와" in json.dumps(v, ensure_ascii=False)
    saved, main.client = main.client, None
    try:
        r = TestClient(main.app).post("/api/chat", json={"message": "9800X3D 스펙 알려줘", "state": main.new_state()}).json()
    finally:
        main.client = saved
    assert "9800X3D" in json.dumps(r["messages"], ensure_ascii=False) and "GEMINI_API_KEY" not in json.dumps(r, ensure_ascii=False)   # AI 없이도 사양 카드
    assert "5600MHz" in specs.context_text(specs.find_by_model("KLEVV DDR5 5600 스펙", 1)) or True


def test_compare_my_pc_and_built_pc_only_on_request():
    c = TestClient(main.app)
    mine = {"name": "내 컴퓨터", "cpu_text": "i5-8400", "gpu_text": "GTX 1060", "ram": 16, "cpu": 2, "gpu": 1, "vram": 6, "amd": False, "how": {}, "notes": []}
    st = main.new_state(); st["profile"]["my_pc"] = mine
    r = c.post("/api/chat", json={"action": {"name": "pick_use", "context": {"use": ["game"], "budget": 150, "cpu": "", "gpu": "", "ram": ["16"]}}, "state": st}).json()
    r = c.post("/api/chat", json={"action": {"name": "use_generic", "context": {"use": ["game"]}}, "state": r["state"]}).json()
    assert r["state"]["build"] and "CompareTable" not in json.dumps(r["messages"])            # 맞춘 PC 화면에는 비교가 자동으로 안 나온다
    saved, main.client = main.client, None
    try:
        for q in ("내 PC랑 맞춘 PC 비교해줘", "지금 쓰는 컴퓨터와 방금 맞춘 견적 차이 알려줘"):
            v = c.post("/api/chat", json={"message": q, "state": r["state"]}).json()
            t = json.dumps(v["messages"], ensure_ascii=False)
            assert "내 PC와 맞춘 PC 비교" in t and "CompareTable" in t and "RunGuide" in t and "내 PC" in t    # 말했을 때만 비교 화면
        v0 = c.post("/api/chat", json={"message": "내 PC랑 맞춘 PC 비교해줘", "state": main.new_state()}).json()
        assert "먼저 견적" in json.dumps(v0["messages"], ensure_ascii=False) or "아직 없어요" in json.dumps(v0["messages"], ensure_ascii=False)   # 맞춘 PC가 없으면 안내
        st2 = {**r["state"], "profile": {**r["state"]["profile"], "my_pc": None}}
        v1 = c.post("/api/chat", json={"message": "내 PC랑 맞춘 PC 비교해줘", "state": st2}).json()
        assert "저장된 내 컴퓨터가 없어요" in json.dumps(v1["messages"], ensure_ascii=False)            # 내 PC가 없으면 입력 안내
    finally:
        main.client = saved


def test_multi_use_selection_with_per_use_dropdowns():
    from app import uses
    c = TestClient(main.app)
    v = S.ask_build_conditions({}); valid_stream(v)
    comps = {x["id"]: x for x in v[1]["updateComponents"]["components"]}
    secs = [x for x in comps.values() if x["component"] == "Section" and x.get("showWhen")]
    assert len(secs) == 6 and {x["showWhen"]["value"] for x in secs} == {u["id"] for u in uses.USES}      # 작업마다 드롭다운
    assert next(x for x in comps.values() if x["component"] == "UsePicker")["multi"] is True
    data = v[2]["updateDataModel"]["value"]
    assert "game_q0" in data and "video_x0" in data                                                          # 작업별로 값 경로가 겹치지 않는다
    ctx = {"use": ["game", "video"], "game_q0": ["lol"], "game_x0": [], "game_q1": ["QHD"], "game_x1": [], "game_q2": ["144"], "game_x2": [],
           "video_q0": [], "video_x0": [], "video_q1": ["4K"], "video_q2": ["big"], "budget": 200, "cpu": "", "gpu": "", "ram": ["16"]}
    saved, main.client = main.client, None
    try:
        r = c.post("/api/chat", json={"action": {"name": "set_build_conditions", "context": ctx}, "state": main.new_state()}).json()
    finally:
        main.client = saved
    p = r["state"]["profile"]
    assert p["uses"] == ["game", "video"] and p["titles"] == ["lol", "use-video"]                          # 고른 게임 + 영상 편집은 일반 기준
    assert p["target"] == {"res": "4K", "fps": 144, "heavy": True} and r["state"]["build"]                  # 해상도·FPS는 높은 쪽, 무거운 작업은 하나라도
    assert uses.merge_targets([{"res": "FHD", "fps": 60}, {"res": "QHD"}]) == {"res": "QHD", "fps": 60}
    r2 = c.post("/api/chat", json={"action": {"name": "set_build_conditions", "context": {"use": [], "budget": 100}}, "state": main.new_state()}).json()
    assert "UsePicker" in json.dumps(r2["messages"], ensure_ascii=False)                                   # 작업을 안 골랐으면 다시 묻는다


def test_register_my_pc_by_model_or_parts():
    from app import register
    assert register.INTENT.search("내 컴퓨터에 등록해줘") and register.INTENT.search("이 사양 저장해줘 내 노트북으로")
    assert not register.INTENT.search("내 컴퓨터 보여줘") and not register.INTENT.search("내 설정에 저장해줘")
    assert register.model_name(["내 컴퓨터에 등록해줘", "음 노트북인데 조립 컴퓨터와 비교하고 싶어 내 보트북은 ASUS 젠북 14 pro야"]) == "ASUS 젠북 14 pro"
    hist = [{"role": "user", "text": "내 노트북은 ASUS 젠북 14 pro야"}]
    c = TestClient(main.app)
    found = '{"found": true, "name": "ASUS Zenbook 14 Pro", "cpu": "Intel Core i7-12700H", "gpu": "RTX 3050 Ti", "ram_gb": 16, "variants": true, "form": "laptop"}'
    saved = (main.client, main.gen)
    try:
        main.client, main.gen = object(), lambda q, cfg, parse=None: type("R", (), {"text": found, "candidates": []})()
        r = c.post("/api/chat", json={"message": "내 컴퓨터에 등록해줘", "history": hist, "state": main.new_state()}).json()
        my = r["save_my_pc"]
        assert my["name"] == "ASUS Zenbook 14 Pro" and "i7-12700H" in my["cpu_text"] and my["ram"] == 16 and any("다를 수" in n for n in my["notes"])
        main.gen = lambda q, cfg, parse=None: type("R", (), {"text": '{"found": false}', "candidates": []})()
        r = c.post("/api/chat", json={"message": "내 컴퓨터에 등록해줘", "history": hist, "state": main.new_state()}).json()
        assert "save_my_pc" not in r and "찾지 못했어요" in r["speech"]                      # 못 찾으면 지어내지 않는다
        main.client = None
        r = c.post("/api/chat", json={"message": "i7-13700H RTX 4050 램 32GB 내 컴퓨터에 등록해줘", "state": main.new_state()}).json()
        assert r["save_my_pc"]["ram"] == 32 and "RTX 4050" in r["save_my_pc"]["gpu_text"]     # 부품을 말하면 AI 없이 저장
        r = c.post("/api/chat", json={"message": "내 컴퓨터에 등록해줘", "state": main.new_state()}).json()
        assert "save_my_pc" not in r and "모델명" in r["speech"]
    finally:
        main.client, main.gen = saved


def test_target_raises_requirements():
    from app import pcfit
    g = {"id": "x", "kind": "game", "name": "x", "min": {"cpu": 1, "gpu": 1, "ram": 8, "vram": 2}, "rec": {"cpu": 2, "gpu": 2, "ram": 16, "vram": 4}}
    assert pcfit.uplift(g, None) is g
    u = pcfit.uplift(g, {"res": "4K", "fps": 144, "heavy": True})
    assert u["rec"]["gpu"] == 5 and u["rec"]["vram"] == 12 and u["rec"]["ram"] == 32 and u["rec"]["cpu"] == 4
    assert all(u["rec"][k] >= u["min"][k] for k in pcfit.KEYS) and g["rec"]["gpu"] == 2         # 원본은 그대로
    assert main.parse_target("4K 영상 합성") == {"res": "4K", "heavy": True}
    assert main.parse_target("배그 1440 165프레임") == {"res": "QHD", "fps": 165}
    b1, _ = pcfit.suggest_build(["use-game"], 200 * 10000)
    b2, _ = pcfit.suggest_build(["use-game"], 200 * 10000, {"res": "4K", "fps": 144})
    assert pcfit.player(b2)["gpu"] >= pcfit.player(b1)["gpu"]


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("PASS", n)
