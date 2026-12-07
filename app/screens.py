"""화면(서피스) 구성: 대화 흐름표의 각 턴을 A2UI 메시지로 만든다."""
import os
import re

from .a2ui import Surface, path
from .compat import CATS, CAT_LABEL, check_build, missing, parts_of, status_of, total, part_status_in
from . import pcfit
from . import wizard
from .rag import GAME_BY_ID, GAMES, GUIDE, PARTS
from .uses import USES, USE_BY_ID

USAGES = ["사무/인강", "대학생", "영상편집", "게임", "코딩", "3D/디자인", "휴대성", "가성비"]


def _laptop_specs(l):
    return [l["cpu"], l["gpu"], f"RAM {l['ram_gb']}GB", f"SSD {l['ssd_gb']}GB",
            l["display"], f"{l['weight_kg']}kg", f"배터리 {l['battery']}"]


# ---------- 공통 ----------
def text_only(msg):
    s = Surface()
    return s.messages([s.text(msg)])


def error_view(msg, retry_message=None):
    s = Surface()
    kids = [s.add("InfoAlert", title="문제가 생겼어요", message=msg, tone="error")]
    if retry_message:
        kids.append(s.button("다시 시도", "answer", user_message=retry_message, variant="primary"))
    return s.messages(kids)


def build_enabled():
    """PC 조립 모드 기능 스위치 (기본 꺼짐: 이후 업데이트 항목). 켜려면 ENABLE_BUILD=1"""
    return os.getenv("ENABLE_BUILD") != "0"


PERF_FPS = [48, 56, 44, 70, 78, 66, 82, 74, 88, 96, 84, 102, 92, 110, 100, 118, 124, 130, 136, 142]   # 홈 '예상 성능' 패널의 예시 값(실제 측정값이 아님)


def welcome():
    s = Surface()
    if not build_enabled():
        return s.messages([
            s.add("Heading", text="어떤 노트북을 찾으세요?", sub="말로 하거나 버튼을 눌러 시작하세요."),
            s.row([s.button("노트북 추천받기", "set_mode", {"mode": "laptop"}, variant="primary"),
                   s.button("부품 쉽게 알아보기", "guide_menu")]),
            s.text("스펙이 어렵다면 ‘부품 쉽게 알아보기’부터 눌러 보세요.", "caption"),
            s.text("예) “대학생인데 150만원 이하로 가벼운 노트북 추천해줘”", "caption"),
            s.text("예) “영상편집용으로 300만원 안쪽 노트북 보여줘”", "caption"),
            s.text("PC 조립 견적은 다음 업데이트에서 추가될 예정이에요.", "caption"),
        ])
    def chip(label, tone, name, ctx=None):
        a = {"name": name}
        if ctx:
            a["context"] = ctx
        return s.add("MenuChip", label=label, tone=tone, action={"event": a})
    kids = [
        s.add("Heading", text="어떤 걸 도와드릴까요?", sub="말로 하거나 버튼을 눌러 시작하세요.", variant="question"),
        s.row([chip("노트북 추천받기", "laptop", "set_mode", {"mode": "laptop"}),
               chip("내 용도에 맞는 PC", "pc", "set_mode", {"mode": "build"})]),
        s.row([chip("부품 쉽게 알아보기", "guide", "guide_menu"), chip("내 컴퓨터", "mypc", "show_my_pc"),
               s.button("내 설정", "show_settings")]),
        s.text("예) “대학생인데 150만원 이하로 가벼운 노트북 추천해줘”", "caption"),
        s.text("예) “롤이랑 배그 하는데 120만원으로 PC 맞춰줘”", "caption"),
        s.text("예) “Stable Diffusion 돌릴 PC 300만원”", "caption"),
    ]
    return s.messages(kids)


def ask_usage(profile):
    s = Surface()
    s.data = {"usage": profile.get("usage") or []}
    pick = s.add("ChoicePicker", label="어떤 용도로 쓰실 건가요? (여러 개 선택 가능)",
                 options=[{"label": u, "value": u} for u in USAGES], value=path("/usage"),
                 variant="multipleSelection", displayStyle="chips")
    ok = s.button("선택 완료", "set_usage", {"usage": path("/usage")}, variant="primary")
    return s.messages([pick, ok])


BUDGET_MIN, BUDGET_MAX = 50, 600   # 만원. 슬라이더 양 끝이자 직접 입력 허용 범위
BUDGET_MAX_PC = 500                # PC 맞춤 모드(가장 비싼 구성도 약 3백만원대)

PREF_OPTIONS =["상관없음", "가벼운 게 중요해요", "배터리가 중요해요", "화면이 큰 게 좋아요"]
PREF_TEXT = {"가벼운 게 중요해요": "가벼운 무게 중시", "배터리가 중요해요": "배터리 오래가는 것 중시",
             "화면이 큰 게 좋아요": "큰 화면 선호"}


WEB_AI = ["ChatGPT", "Claude", "Gemini", "Copilot", "Perplexity"]   # 웹으로 쓰는 AI 서비스(PC 사양과 무관, 참고용)


def _st(profile):
    return profile.get("settings") or {}


def default_titles(profile):
    """저장된 내 설정의 게임·로컬 AI (PC 조건 카드를 미리 채울 때 쓴다)"""
    st = _st(profile)
    ids = [g["id"] for g in st.get("games") or [] if g.get("id") in GAME_BY_ID] + [i for i in st.get("local_ai") or [] if i in GAME_BY_ID]
    return list(dict.fromkeys(ids))


def default_budget(profile):
    return profile.get("budget_man") or _st(profile).get("budget_man") or 150


def _save_option(s, p):
    return s.add("ChoicePicker", label="", options=[{"label": "이 선택을 내 설정으로 저장", "value": "save"}],
                 value=path(p), variant="multipleSelection", displayStyle="chips")


def _saved_uses(st):
    """저장된 작업 종류. 예전에 저장한 설정(작업 종류 없음)은 게임·AI 유무로 짐작한다."""
    if isinstance(st.get("uses"), list):
        return [u for u in st["uses"] if u in USE_BY_ID]
    out = []
    if st.get("games"):
        out.append("game")
    if st.get("local_ai"):
        out.append("ai")
    out += [u for u in (st.get("programs") or {}) if u in USE_BY_ID and u not in out]
    return out


def settings_view(profile, note=None):
    """내 설정 1단계: 큰 개념(주로 하는 작업)을 먼저 고른다. 고른 작업마다 2단계에서 세부 항목을 묻는다."""
    s = Surface()
    st = _st(profile)
    s.data = {"uses": _saved_uses(st)}
    kids = [s.add("Heading", text="내 설정 · 1단계", sub="먼저 주로 하는 작업을 모두 골라 주세요. 고른 작업마다 세부 내용을 이어서 물어봐요. 이 브라우저에만 저장돼요.")]
    if note:
        kids.append(s.add("InfoAlert", message=note, tone="info"))
    kids.append(s.add("ChoicePicker", label="주로 하는 작업 (여러 개 가능)", variant="multipleSelection", displayStyle="chips",
                      options=[{"label": u["label"], "value": u["id"]} for u in USES], value=path("/uses")))
    mine = profile.get("my_pc")
    if mine:
        kids.append(s.card(s.row([s.text(f"내 컴퓨터 · {mine.get('name', '내 컴퓨터')}  ({mine.get('cpu_text', '-')} / {mine.get('gpu_text', '-')} / {mine.get('ram', '-')}GB)"),
                                  s.button("보기", "show_my_pc")])))
    kids.append(s.row([s.button("다음: 세부 설정", "settings_details", {"uses": path("/uses")}, variant="primary"),
                       s.button("초기화", "clear_settings"), s.button("처음으로", "restart")]))
    return s.messages([s.card(s.col(kids))])


def settings_details_view(profile, uses, note=None):
    """내 설정 2단계: 고른 작업별 세부 질문(프로그램 이름 등) + 쓰는 AI 서비스 + 기본값"""
    s = Surface()
    st = _st(profile)
    uses = [u for u in uses if u in USE_BY_ID]
    gids = [g["id"] for g in st.get("games") or [] if g.get("id") in GAME_BY_ID]
    lids = [i for i in st.get("local_ai") or [] if i in GAME_BY_ID]
    progs = st.get("programs") or {}
    web = [w for w in st.get("web_ai") or [] if isinstance(w, str)]
    web_opts = WEB_AI + [w for w in web if w not in WEB_AI]
    pref = st.get("pref") if st.get("pref") in PREF_OPTIONS else "상관없음"
    s.data = {"uses": uses, "games": gids, "extra": [], "localai": lids, "webai": [w for w in web if w in web_opts], "webextra": [],
              "budget": st.get("budget_man") or 150, "pref": [pref]}
    ctx = {"uses": path("/uses"), "games": path("/games"), "extra": path("/extra"), "localai": path("/localai"),
           "webai": path("/webai"), "webextra": path("/webextra"), "budget": path("/budget"), "pref": path("/pref")}

    def group(title, sub, inner, drop=False):
        if drop:                                      # 고른 작업은 드롭다운으로 펼쳐서 설정한다
            items = ([s.text(sub, "caption")] if sub else []) + inner
            return s.add("Section", title=f"{title} 세부 설정", children=items, collapsed=False)
        head = s.add("Heading", text=title, **({"sub": sub} if sub else {}))
        return s.card(s.col([head] + inner))
    kids = [s.add("Heading", text="내 설정 · 2단계", sub="고른 작업의 세부 내용을 알려 주세요. 비워 두어도 돼요.")]
    if note:
        kids.append(s.add("InfoAlert", message=note, tone="info"))
    if not uses:
        kids.append(s.add("InfoAlert", message="고른 작업이 없어요. ‘이전’으로 돌아가 작업을 고르거나, 아래 기본값만 저장해도 돼요.", tone="warning"))
    for uid in uses:
        u = USE_BY_ID[uid]
        if uid == "game":
            game_chips = [g for g in GAMES if g["kind"] == "game" and not g.get("generic") and (not g.get("source") or g["id"] in gids)]
            kids.append(group("게임", "즐기는 게임을 고르거나 직접 적으세요. 없는 게임은 AI가 사양을 찾아와요.", [
                s.add("ChoicePicker", label="", variant="multipleSelection", displayStyle="chips",
                      options=[{"label": g["name"], "value": g["id"]} for g in game_chips], value=path("/games")),
                s.add("TagInput", label="게임 이름 (예: 몬스터 헌터 와일즈)", placeholder="게임 이름 (Enter로 추가)", value=path("/extra"))], drop=True))
        elif uid == "ai":
            local_chips = [g for g in GAMES if g["kind"] == "ai" and not g.get("generic") and (not g.get("source") or g["id"] in lids)]
            kids.append(group("로컬 AI", "내 PC에서 직접 돌리는 모델이에요. (웹으로 쓰는 AI는 아래에서)", [
                s.add("ChoicePicker", label="모델 이름과 크기", variant="multipleSelection", displayStyle="chips",
                      options=[{"label": g["name"], "value": g["id"]} for g in local_chips], value=path("/localai"))], drop=True))
        else:
            keep = [x["id"] for x in progs.get(uid) or [] if x.get("id") in GAME_BY_ID]
            s.data["keep_" + uid], s.data["extra_" + uid] = keep, []
            inner = []
            if keep:
                inner.append(s.add("ChoicePicker", label="저장된 프로그램", variant="multipleSelection", displayStyle="chips",
                                   options=[{"label": GAME_BY_ID[i]["name"], "value": i} for i in keep], value=path("/keep_" + uid)))
            inner.append(s.add("TagInput", label=" · ".join(u["asks"][:1]) + " (AI가 사양을 찾아와요)", placeholder="프로그램 이름 (Enter로 추가)",
                               value=path("/extra_" + uid)))
            inner.append(s.text("가장 무거운 작업은 PC를 맞출 때 채팅으로 알려 주세요. " + u["example"], "caption"))
            kids.append(group(u["label"], None, inner, drop=True))
            ctx["keep_" + uid], ctx["extra_" + uid] = path("/keep_" + uid), path("/extra_" + uid)
    kids.append(group("쓰는 AI 서비스 (웹)", "ChatGPT처럼 웹으로 쓰는 AI예요. PC 사양과는 상관없지만 맞춤 설명에 참고해요.", [
        s.add("ChoicePicker", label="", variant="multipleSelection", displayStyle="chips",
              options=[{"label": w, "value": w} for w in web_opts], value=path("/webai")),
        s.add("TagInput", label="그 밖에 쓰는 서비스", placeholder="서비스 이름 (Enter로 추가)", value=path("/webextra"))]))
    kids.append(group("기본값", None, [
        s.add("BudgetInput", label="기본 예산", min=BUDGET_MIN, max=BUDGET_MAX, step=10, unit="만원", value=path("/budget")),
        s.add("ChoicePicker", label="더 중요한 게 있나요?", variant="mutuallyExclusive", displayStyle="chips",
              options=[{"label": o, "value": o} for o in PREF_OPTIONS], value=path("/pref"))]))
    kids.append(s.row([s.button("설정 저장", "save_settings", ctx, variant="primary"), s.button("이전", "show_settings"),
                       s.button("처음으로", "restart")]))
    return s.messages(kids)


def ask_conditions(profile, note=None):
    """용도·예산·선호를 한 장의 입력 카드에 모은다 (선택지를 여러 화면으로 쪼개지 않는다)."""
    s = Surface()
    sp = _st(profile).get("pref")
    s.data = {"usage": profile.get("usage") or [], "budget": default_budget(profile), "pref": [sp if sp in PREF_OPTIONS else "상관없음"], "save": []}
    kids = [s.add("Heading", text="조건을 알려 주세요", sub="한 번에 고르고 아래 버튼을 누르면 추천해 드려요.")]
    if note:
        kids.append(s.add("InfoAlert", message=note, tone="warning"))
    kids += [
        s.add("ChoicePicker", label="① 어떤 용도로 쓰세요? (여러 개 가능)",
              options=[{"label": u, "value": u} for u in USAGES], value=path("/usage"),
              variant="multipleSelection", displayStyle="chips"),
        s.add("BudgetInput", label="② 예산", min=BUDGET_MIN, max=BUDGET_MAX, step=10, unit="만원", value=path("/budget")),
        s.add("ChoicePicker", label="③ 더 중요한 게 있나요?",
              options=[{"label": o, "value": o} for o in PREF_OPTIONS], value=path("/pref"),
              variant="mutuallyExclusive", displayStyle="chips"),
        _save_option(s, "/save"),
        s.button("이 조건으로 추천받기", "set_conditions",
                 {"usage": path("/usage"), "budget": path("/budget"), "pref": path("/pref"), "save": path("/save")}, variant="primary"),
    ]
    return s.messages([s.card(s.col(kids))])


def _pc_fields(s, profile):
    """예산 + 내 컴퓨터(선택) 입력칸과, 그 값을 서버로 보내는 context 경로"""
    mine = profile.get("my_pc") or {}
    saved = bool(mine) and mine.get("kind") != "manual-empty"
    s.data = {"use": [profile.get("use")] if profile.get("use") else [], "budget": default_budget(profile),
              "cpu": (mine.get("cpu_text") if saved and not str(mine.get("cpu_text", "")).startswith("(") else "") or "",
              "gpu": (mine.get("gpu_text") if saved and mine.get("gpu_text") != "내장그래픽" else "") or "",
              "ram": [str(mine.get("ram") or 16)]}
    pc = [s.add("TextInput", label="CPU (예: i5-8400, 라이젠 5 3600)", placeholder="모르면 비워 두세요", value=path("/cpu")),
          s.add("TextInput", label="그래픽카드 (예: GTX 1060 6GB, RTX 3060)", placeholder="없거나 모르면 비워 두세요(내장그래픽)", value=path("/gpu")),
          s.add("ChoicePicker", label="메모리", variant="mutuallyExclusive", displayStyle="chips",
                options=[{"label": f"{g}GB", "value": str(g)} for g in (8, 16, 32, 64)], value=path("/ram")),
          s.text("입력한 내용은 이 브라우저에만 저장돼요.", "caption")]
    return pc, saved, {"budget": path("/budget"), "cpu": path("/cpu"), "gpu": path("/gpu"), "ram": path("/ram")}


def ask_build_conditions(profile, note=None):
    """PC 모드 1단계: 작업을 여러 개 고르고, 고른 작업마다 드롭다운으로 세부 설정 + 예산 + 내 컴퓨터(선택)"""
    s = Surface()
    pc, saved, ctx = _pc_fields(s, profile)
    chosen = [u for u in (profile.get("uses") or ([profile["use"]] if profile.get("use") else [])) if u in USE_BY_ID]
    s.data["use"] = chosen
    ctx["use"] = path("/use")
    kids = [s.add("Heading", text="내 PC 맞추기", sub="하는 작업을 모두 고르면, 고른 작업마다 세부 설정이 나타나요.")]
    if note:
        kids.append(s.add("InfoAlert", message=note, tone="warning"))
    kids += [
        s.add("Heading", text="1. 어떤 작업을 할 PC인가요? (여러 개 가능)", variant="section"),
        s.add("UsePicker", options=[{"label": u["label"], "value": u["id"]} for u in USES], value=path("/use"), multi=True)]
    for u in USES:                                    # 고른 작업의 세부 설정만 드롭다운으로 나타난다(안 고른 작업은 숨김)
        inner = _question_widgets(s, u, u["id"] + "_", s.data, ctx)
        inner.append(s.text(u["example"], "caption"))
        kids.append(s.add("Section", title=f"{u['label']} 세부 설정 (선택)", children=inner, collapsed=True,
                          showWhen={"path": "/use", "value": u["id"]}))
    kids += [
        s.add("BudgetInput", label="2. 예산", min=BUDGET_MIN, max=BUDGET_MAX_PC, step=10, unit="만원", value=path("/budget")),
        s.add("Section", title="3. 내 컴퓨터 (선택) — 지금 쓰는 PC와 비교하고 싶다면", children=pc, collapsed=not saved),
    ]
    kids.append(s.col([s.button("이 조건으로 PC 맞추기", "set_build_conditions", ctx, variant="primary"),
                       s.button("내 PC로 돌아가는지만 보기", "check_my_pc", dict(ctx, reuse=True)),
                       s.button("부품별로 직접 고르기", "start_wizard", dict(ctx, reuse=True))]))
    return s.messages([s.card(s.col(kids))])


def _question_widgets(s, u, prefix, data, ctx):
    """용도 하나의 세부 질문(선택지 칩 + 직접 입력)을 만든다. prefix는 여러 용도를 한 카드에 둘 때 값 경로가 겹치지 않게 붙인다."""
    kids = []
    for i, q in enumerate(u["questions"]):
        opts = q["options"]
        if opts in ("game", "ai"):
            opts = [[g["name"], g["id"]] for g in GAMES if g["kind"] == opts and not g.get("generic") and not g.get("source")]
        kq, kx = f"{prefix}q{i}", f"{prefix}x{i}"
        data[kq], data[kx] = [], []
        ctx[kq], ctx[kx] = path("/" + kq), path("/" + kx)
        label = f"{i + 1}. {q['label']}"
        if opts:
            kids.append(s.add("ChoicePicker", label=label, variant="multipleSelection" if q.get("multi") else "mutuallyExclusive",
                              displayStyle="chips", options=[{"label": a, "value": b} for a, b in opts], value=path("/" + kq)))
        if q.get("extra"):
            kids.append(s.add("TagInput", label=label if not opts else "직접 입력", placeholder=q["extra"], value=path("/" + kx)))
    return kids


def use_question_view(use_id, profile, note=None):
    """용도 하나를 골랐을 때의 세부 질문 카드(선택지 + 직접 입력). 채팅창에 한 번에 적어도 된다."""
    s = Surface()
    u = USE_BY_ID[use_id]
    data, ctx = {}, {"use": [use_id]}
    kids = [s.add("Heading", text=f"{u['label']} 작업, 이것만 알려 주세요",
                  sub="아래에서 고르거나 직접 적어 주세요. 채팅 입력창에 한 번에 적거나 말해도 돼요.")]
    kids += _question_widgets(s, u, "", data, ctx)
    kids.append(s.text(u["example"], "caption"))
    if note:
        kids.append(s.add("InfoAlert", message=note, tone="info"))
    kids.append(s.row([s.button("이 조건으로 PC 맞추기", "use_submit", ctx, variant="primary"),
                       s.button("일반 기준으로 바로 맞추기", "use_generic", {"use": [use_id]}),
                       s.button("다른 작업 고르기", "ask_build_conditions")]))
    s.data = data
    return s.messages([s.card(s.col(kids))])


def my_pc_card(s, my):
    rows = [{"label": "CPU", "value": my.get("cpu_text", "-")}, {"label": "그래픽", "value": my.get("gpu_text", "-")},
            {"label": "메모리", "value": f"{my.get('ram', '-')}GB"}]
    if my.get("parts"):
        rows += [{"label": p["label"], "value": p["name"]} for p in my["parts"] if p.get("cat") not in ("cpu", "gpu", "ram")]
    how = my.get("how") or {}
    src = str(how.get("all") or "")
    tag = ("AI가 찾은 추정 사양" if src.startswith("AI") else "구매한 구성에서 자동 저장") if src else "직접 입력 (" + ", ".join(f"{k}:{v}" for k, v in how.items()) + ")" if how else "직접 입력"
    return s.add("MyPcCard", name=my.get("name", "내 컴퓨터"), source=tag, rows=rows, notes=my.get("notes") or [],
                 levels={"cpu": my.get("cpu"), "gpu": my.get("gpu"), "vram": my.get("vram")})


def my_pc_view(profile, ids, note=None):
    """내 PC로 고른 게임·AI가 어느 정도 돌아가는지 + 쾌적하게 하려면 무엇을 바꿔야 하는지(업그레이드)"""
    s = Surface()
    my = profile["my_pc"]
    kids = [s.add("Heading", text="내 PC 진단", sub=note or "내 컴퓨터로 고른 게임·AI가 어느 정도 돌아가는지 봤어요."), my_pc_card(s, my)]
    tg = profile.get("target")
    rows = pcfit.evaluate_mine(my, ids, tg)
    n_ok = sum(r["status"] == "rec" for r in rows)
    kids.append(s.add("RunGuide", title="내 PC로는?", rows=rows, summary=f"{len(rows)}개 중 {n_ok}개를 쾌적하게 즐길 수 있어요"))
    plan = pcfit.upgrade_plan(my, ids, tg)
    if plan["hints"]:
        est = f" 부품 값은 대략 {plan['est_krw']:,}원부터예요." if plan["est_krw"] else ""
        kids.append(s.add("InfoAlert", title="전부 쾌적하게 하려면", tone="info",
                          message="바꿔야 할 것: " + ", ".join(plan["hints"]) + "." + est + " (메인보드·파워 호환은 따로 확인해야 해요)"))
    else:
        kids.append(s.add("InfoAlert", tone="info", message="지금 PC로 고른 게임·AI를 모두 쾌적하게 즐길 수 있어요. 바꿀 필요가 없어요."))
    kids.append(s.row([s.button("이 조건으로 새 PC 맞추기", "set_build_conditions", {"games": [], "ai": [], "extra": [], "budget": profile.get("budget_man") or 150,
                                                                              "cpu": "", "gpu": "", "ram": [str(my.get("ram", 16))], "reuse": True}, variant="primary"),
                       s.button("다시 입력", "ask_build_conditions")]))
    return s.messages(kids)


def my_pc_empty():
    s = Surface()
    return s.messages([s.add("InfoAlert", title="저장된 내 컴퓨터가 없어요", tone="info",
                             message="컴퓨터를 사고 견적서에서 ‘구매했어요’를 누르면 스펙이 자동으로 저장돼요. 지금 쓰는 PC는 직접 입력할 수도 있어요."),
                       s.row([s.button("직접 입력하기", "ask_build_conditions", variant="primary"), s.button("내 설정", "show_settings"), s.button("처음으로", "restart")])])


def compare_view(build, profile):
    """내 PC와 맞춘 PC 비교: 사양 표 + 같은 작업을 각각 어느 정도 돌리는지 + 가격. 말로 요청했을 때만 보여 준다."""
    s = Surface()
    mine, P = profile["my_pc"], parts_of(build)
    q, lv = pcfit.player(build), mine
    gname = P["gpu"]["name"] if "gpu" in P else "내장그래픽"
    tg = profile.get("target")
    cap = pcfit.target_caption(tg)
    kids = [s.add("Heading", text="내 PC와 맞춘 PC 비교", sub="지금 쓰는 PC와 방금 맞춘 PC를 같은 기준으로 견줘 봤어요." + (f" ({cap} 기준)" if cap else "")),
            s.add("CompareTable", columns=["내 PC", "맞춘 PC"], rows=[
                {"label": "CPU", "values": [f"{mine.get('cpu_text', '-')} ({lv.get('cpu')}단계)", f"{P['cpu']['name']} ({q['cpu']}단계)"]},
                {"label": "그래픽", "values": [f"{mine.get('gpu_text', '-')} ({lv.get('gpu')}단계)", f"{gname} ({q['gpu']}단계)"]},
                {"label": "그래픽 메모리", "values": [f"{lv.get('vram', 0)}GB", f"{q['vram']}GB"]},
                {"label": "메모리", "values": [f"{lv.get('ram', '-')}GB", f"{q['ram']}GB"]},
                {"label": "가격", "values": ["이미 가지고 있어요", f"{total(build):,}원"]}])]
    titles = [t for t in (profile.get("titles") or []) if t in GAME_BY_ID]
    if titles:
        rows = pcfit.evaluate_all(build, titles, mine, tg)
        n_new = sum(r["status"] == "rec" for r in rows)
        n_old = sum((r.get("mine") or {}).get("status") == "rec" for r in rows)
        kids.append(s.add("RunGuide", title="같은 작업, 어느 쪽이 더 잘 돌아가요?", rows=rows, compare=True,
                          summary=f"쾌적하게 돌아가는 작업: 내 PC {n_old}개 → 맞춘 PC {n_new}개 (총 {len(rows)}개)"))
        if n_new <= n_old:
            kids.append(s.add("InfoAlert", tone="info", message="이 조건에서는 맞춘 PC가 내 PC보다 나아지는 점이 크지 않아요. 부품만 일부 바꾸는 방법도 ‘내 PC 진단’에서 볼 수 있어요."))
    kids.append(s.row([s.button("내 PC 진단 보기", "check_my_pc", {"reuse": True, "budget": profile.get("budget_man") or 150, "cpu": "", "gpu": "", "ram": [str(mine.get("ram", 16))]}),
                       s.button("견적서 보기", "show_build", variant="primary")]))
    return s.messages(kids)


def my_pc_saved(my):
    s = Surface()
    kids = [s.add("Heading", text="내 컴퓨터로 저장했어요", sub="앞으로 게임·프로그램이 돌아가는지 이 사양으로 바로 비교할 수 있어요."),
            my_pc_card(s, my),
            s.text("저장 위치: 이 브라우저(서버에는 저장되지 않아요). 브라우저 데이터를 지우면 사라져요.", "caption"),
            s.row([s.button("내 프로그램 돌아가는지 보기", "ask_build_conditions", variant="primary"), s.button("처음으로", "restart")])]
    return s.messages(kids)


def my_pc_show(my):
    s = Surface()
    return s.messages([s.add("Heading", text="내 컴퓨터"), my_pc_card(s, my),
                       s.row([s.button("프로그램 돌아가는지 보기", "ask_build_conditions", variant="primary"),
                              s.button("지우기", "clear_my_pc"), s.button("내 설정", "show_settings"), s.button("처음으로", "restart")])])


def ask_budget(profile):
    s = Surface()
    s.data = {"budget": profile.get("budget_man") or 150}
    sl = s.add("BudgetInput", label="예산", min=BUDGET_MIN, max=BUDGET_MAX, step=10, unit="만원", value=path("/budget"))
    ok = s.button("이 예산으로 정하기", "set_budget", {"budget": path("/budget")}, variant="primary")
    return s.messages([sl, ok])


# ---------- 노트북 ----------
def recommend(picks, profile):
    """picks: [(laptop, reason, score)]"""
    s = Surface()
    budget = profile.get("budget_man")
    fits = {l["id"]: fit(l, profile) for l, _, _ in picks}
    picks = sorted(picks, key=lambda t: (-fits[t[0]["id"]]["score"], t[0]["price_krw"]))   # 잘 맞는 순, 같으면 저렴한 순
    head = f"조건에 맞는 노트북 {len(picks)}개" + (f" · 예산 {budget}만원" if budget else "")
    kids = [s.add("Heading", text=head, sub="내 용도에 잘 맞는 순서예요. 막대가 길수록 잘 맞아요.")]
    cards = []
    for i, (l, reason, _) in enumerate(picks):
        f = fits[l["id"]]
        cards.append(s.add("LaptopCard", name=f"{l['brand']} {l['name']}", price=l["price_krw"],
                           fit={k: f[k] for k in ("score", "verdict", "strengths", "weaknesses")},
                           specs=_laptop_specs(l), reason=reason,
                           variant="featured" if i == 0 else "default",
                           actionLabel="이걸로 견적 보기",
                           action={"event": {"name": "pick_laptop", "context": {"id": l["id"]}}}))
    kids.append(s.list(cards))
    if len(picks) >= 2:
        kids.append(s.add("Heading", text="한눈에 비교", variant="section"))
        rows = [("내 용도 적합도", lambda l: f"{fits[l['id']]['score']}점"),
                ("가격", lambda l: f"{l['price_krw']:,}원"), ("CPU", lambda l: l["cpu"]),
                ("GPU", lambda l: l["gpu"]), ("RAM", lambda l: f"{l['ram_gb']}GB"),
                ("SSD", lambda l: f"{l['ssd_gb']}GB"), ("디스플레이", lambda l: l["display"]),
                ("무게", lambda l: f"{l['weight_kg']}kg"), ("배터리", lambda l: l["battery"])]
        kids.append(s.add("CompareTable", columns=[f"{l['brand']} {l['name']}" for l, _, _ in picks],
                          rows=[{"label": n, "values": [f(l) for l, _, _ in picks]} for n, f in rows]))
    kids.append(s.add("Heading", text="스펙 쉽게 보기", sub="숫자가 어렵다면 펼쳐서 확인하세요.", variant="section"))
    for l, _, _ in picks:      # 스펙 숫자를 쉬운 말로 풀어 주기 (초보자용)
        f = fits[l["id"]]
        se = s.add("SpecExplain", name=f"{l['brand']} {l['name']}", score=f["score"], verdict=f["verdict"], rows=f["rows"])
        kids.append(s.add("Section", title=f"{l['brand']} {l['name']} 스펙 쉽게 보기", children=[se], collapsed=len(picks) > 1))
    ev = [s.add("EvidenceCard", sourceName=f"{l['brand']} {l['name']}", snippet=l["note"], score=sc)
          for l, _, sc in picks]
    kids.append(s.add("Section", title="추천 근거 (데이터에서 찾은 내용)", children=ev, collapsed=True))
    kids.append(s.add("InfoAlert", title="안내", tone="info",
                      message="가격은 수집 시점 기준의 데모 데이터이며 실제와 다를 수 있어요. 데이터에 없는 정보는 추측하지 않아요."))
    kids.append(s.row([s.button("조건 바꾸기", "ask_budget"), s.button("스펙이 어려워요", "guide_menu"),
                       s.button("처음으로", "restart")]))
    return s.messages(kids)


def _base_rows(l, profile):
    """스펙 숫자 -> 쉬운 말 (문장). 수준/판정은 spec_rows에서 덧붙인다."""
    use = set(profile.get("usage") or [])
    heavy = bool(use & {"게임", "영상편집", "3D/디자인"})
    carry = bool(use & {"휴대성", "대학생"})
    rows = [dict(label="CPU", value=l["cpu"], tone="ok",
                 plain="‘전체 속도’를 정하는 두뇌예요. 모델명 숫자가 클수록 대체로 빠르지만 세대·종류에 따라 달라요.")]
    g = l["gpu"]
    m = re.search(r"(?:RTX|RX)\s?(\d{4})", g)
    if l["cpu"].startswith("Apple"):
        rows.append(dict(label="그래픽", value=g, tone="warn" if "게임" in use else "good",
                         plain="맥 내장 그래픽이에요. 영상편집엔 강하지만 윈도우 게임은 제한돼요."))
    elif g.startswith("내장"):
        rows.append(dict(label="그래픽", value=g, tone="warn" if heavy else "good",
                         plain="내장그래픽이에요. 사무·인강엔 충분하지만 게임·본격 영상편집·3D는 어려워요."))
    elif m and int(m.group(1)) >= 4070:
        rows.append(dict(label="그래픽", value=g, tone="warn" if "휴대성" in use else "good",
                         plain="고성능 외장그래픽이에요. 게임·영상편집·3D까지 여유로워요. 대신 무겁고 배터리가 짧아요."))
    else:
        rows.append(dict(label="그래픽", value=g, tone="good" if heavy else "ok",
                         plain=("입문용 외장그래픽이에요. 가벼운 작업엔 괜찮지만 본격적인 게임·영상편집엔 아쉬워요."
                                if (m and int(m.group(1)) < 4050)
                                else "입문~중급 외장그래픽이에요. 가벼운 게임과 영상편집에 쓸 만해요.")
                         + ("" if heavy else " 사무 위주라면 필요 이상일 수 있어요.")))
    gb = l["ram_gb"]
    if gb >= 32:
        rows.append(dict(label="메모리", value=f"{gb}GB", tone="good", plain="많아요. 무거운 편집이나 여러 프로그램도 여유로워요."))
    else:
        rows.append(dict(label="메모리", value=f"{gb}GB", tone="ok" if use & {"영상편집", "3D/디자인"} else "good",
                         plain="보통이에요. 사무·인강·가벼운 작업엔 충분해요."
                         + (" 영상편집엔 32GB가 더 안정적이에요." if use & {"영상편집", "3D/디자인"} else "")))
    ssd = l["ssd_gb"]
    rows.append(dict(label="저장공간", value=f"{ssd}GB", tone="good" if ssd >= 1024 else ("ok" if "영상편집" in use else "good"),
                     plain="넉넉해요. 사진·영상·게임을 많이 담아도 여유로워요." if ssd >= 1024
                     else "보통이에요. 사진·영상이 많으면 외장 SSD가 필요할 수 있어요."))
    rows.append(dict(label="화면", value=l["display"], tone="good" if "OLED" in l["display"].upper() else "ok",
                     plain="OLED예요. 색이 선명하고 검은색이 깊어 영상·사진에 좋아요. 배터리는 조금 더 써요."
                     if "OLED" in l["display"].upper() else "무난하고 눈에 편한 일반 화면이에요."))
    w = l["weight_kg"]
    rows.append(dict(label="무게", value=f"{w}kg", tone="good" if w <= 1.3 else ("warn" if carry and w > 1.7 else "ok"),
                     plain="가벼워요. 매일 들고 다니기 편해요." if w <= 1.3
                     else "보통이에요." if w <= 1.7 else "무거워요. 매일 들고 다니기엔 부담돼요."))
    hrs = int((re.search(r"\d+", l["battery"]) or [0])[0]) if re.search(r"\d+", l["battery"]) else 0
    rows.append(dict(label="배터리", value=l["battery"], tone="good" if hrs >= 18 else ("warn" if carry and hrs < 12 else "ok"),
                     plain="길어요. 충전기 없이 하루 종일 쓸 수 있어요." if hrs >= 18
                     else "보통이에요. 반나절 이상 쓸 수 있어요." if hrs >= 12 else "짧아요. 충전기를 들고 다니는 게 좋아요."))
    return rows


# ---------- 스펙 수준(1~5) · 용도별 필요 수준 · 적합도 점수 (규칙 기반, 대략적인 기준) ----------
LABELS = ["CPU", "그래픽", "메모리", "저장공간", "화면", "무게", "배터리"]
# 용도별로 '이 정도는 있어야 편하다'고 보는 수준(1~5). 적혀 있지 않은 항목은 1(상관없음).
NEED = {
    "사무/인강": {"CPU": 2, "메모리": 3, "저장공간": 3, "화면": 2, "배터리": 2},
    "대학생": {"CPU": 2, "메모리": 3, "저장공간": 3, "화면": 2, "무게": 3, "배터리": 3},
    "영상편집": {"CPU": 4, "그래픽": 4, "메모리": 4, "저장공간": 4, "화면": 4},
    "게임": {"CPU": 4, "그래픽": 4, "메모리": 3, "저장공간": 3, "화면": 3},
    "코딩": {"CPU": 3, "메모리": 3, "저장공간": 3, "화면": 3, "무게": 2, "배터리": 2},
    "3D/디자인": {"CPU": 4, "그래픽": 4, "메모리": 4, "저장공간": 4, "화면": 4},
    "휴대성": {"무게": 4, "배터리": 4},
    "가성비": {"CPU": 2, "메모리": 3, "저장공간": 2, "화면": 2},
}


def _hours(l):
    m = re.search(r"\d+", l["battery"])
    return int(m.group()) if m else 0


def levels_of(l):
    c, g = l["cpu"], l["gpu"]
    if "M3 Max" in c: cpu = 5
    elif "M3 Pro" in c: cpu = 4
    elif c.startswith("Apple"): cpu = 3
    elif any(k in c for k in ("Ultra 9", "Ryzen 9", "AI 9")): cpu = 5
    elif any(k in c for k in ("Ultra 7", "Ryzen 7", "i7", "Snapdragon X Elite")): cpu = 4
    else: cpu = 3
    m = re.search(r"RTX\s?(\d{4})", g)
    if c.startswith("Apple"):
        n = int((re.search(r"(\d+)코어", g) or [0, 10])[1]) if re.search(r"(\d+)코어", g) else 10
        gpu = 4 if n >= 30 else 3 if n >= 14 else 2
    elif m:
        n = int(m.group(1)); gpu = 5 if n >= 4080 else 4 if n >= 4070 else 3 if n >= 4050 else 2
    else:
        gpu = 2 if any(k in g for k in ("890M", "760M")) else 1
    gb, ssd, w, h = l["ram_gb"], l["ssd_gb"], l["weight_kg"], _hours(l)
    return {
        "CPU": cpu, "그래픽": gpu,
        "메모리": 5 if gb >= 36 else 4 if gb >= 32 else 3 if gb >= 16 else 1,
        "저장공간": 5 if ssd >= 2048 else 4 if ssd >= 1024 else 3 if ssd >= 512 else 2,
        "화면": 4 if "OLED" in l["display"].upper() else 3,
        "무게": 5 if w <= 1.1 else 4 if w <= 1.3 else 3 if w <= 1.5 else 2 if w <= 1.8 else 1,
        "배터리": 5 if h >= 22 else 4 if h >= 18 else 3 if h >= 14 else 2 if h >= 10 else 1,
    }


def needs_for(profile):
    use = profile.get("usage") or []
    need = {k: (1 if use else 2) for k in LABELS}
    for u in use:
        for k, v in NEED.get(u, {}).items():
            need[k] = max(need[k], v)
    prefs = profile.get("prefs") or ""
    if "가벼" in prefs or "무게" in prefs:
        need["무게"] = max(need["무게"], 4)
    if "배터리" in prefs:
        need["배터리"] = max(need["배터리"], 4)
    return need


def status_of_level(label, level, need):
    """enough(충분) / almost(조금 아쉬움) / short(부족) / over(필요 이상: 돈 낭비일 수 있음)"""
    if level < need - 1:
        return "short"
    if level == need - 1:
        return "almost"
    if level >= need + 2 and label in ("CPU", "그래픽"):
        return "over"
    return "enough"


def spec_rows(l, profile):
    """문장 + 수준(level) + 내 용도 필요 수준(need) + 판정(status). tone은 status에서 파생."""
    lv, nd = levels_of(l), needs_for(profile)
    tone = {"enough": "good", "over": "good", "almost": "ok", "short": "warn"}
    rows = _base_rows(l, profile)
    for r in rows:
        r["level"], r["need"] = lv[r["label"]], nd[r["label"]]
        r["status"] = status_of_level(r["label"], r["level"], r["need"])
        r["tone"] = tone[r["status"]]
    return rows


def fit(l, profile):
    """용도 적합도 0~100점 + 한 줄 평 + 강점/약점. 중요한 항목(필요 수준이 높은 항목)일수록 점수에 크게 반영."""
    rows = spec_rows(l, profile)
    tot = sum(r["need"] for r in rows)
    score = round(100 * sum(r["need"] * min(r["level"] / r["need"], 1) for r in rows) / tot)
    if any(r["status"] == "short" and r["need"] >= 4 for r in rows):   # 핵심 항목이 부족하면 '잘 맞아요'가 될 수 없다
        score = min(score, 70)
    verdict = ("내 용도에 아주 잘 맞아요" if score >= 90 else "내 용도에 잘 맞아요" if score >= 78
               else "쓸 수는 있지만 아쉬운 점이 있어요" if score >= 62 else "내 용도와는 잘 안 맞아요")
    good = sorted([r for r in rows if r["status"] in ("enough", "over")], key=lambda r: (-r["need"], -r["level"]))
    bad = sorted([r for r in rows if r["status"] in ("short", "almost")], key=lambda r: (r["status"] != "short", -r["need"]))
    return {"score": score, "verdict": verdict, "rows": rows,
            "strengths": [f"{r['label']} 충분" for r in good[:2]],
            "weaknesses": [f"{r['label']} {'부족' if r['status'] == 'short' else '조금 아쉬움'}" for r in bad[:3]]}


# ---------- 부품 가이드 (초보자용) ----------
def guide_menu():
    s = Surface()
    kids = [s.add("Heading", text="노트북 부품, 쉽게 알아보기",
                  sub="각 부품이 무슨 일을 하는지, 서로 어떤 영향을 주는지, 살 때 어떻게 판단하면 되는지 알려드려요."),
            s.button("부품끼리 어떤 영향? (먼저 보세요)", "show_guide", {"topic": "overview"}, variant="primary"),
            s.row([s.button(f"{g['emoji']} {g['title'].split(' (')[0]}", "show_guide", {"topic": g["id"]})
                   for g in GUIDE if g["id"] != "overview"]),
            s.text("“램이 뭐예요?”처럼 말로 물어봐도 돼요.", "caption")]
    return s.messages(kids)


def guide_topic(g):
    s = Surface()
    card = s.add("GuideCard", topic=g["id"], emoji=g["emoji"], title=g["title"], oneLine=g["one_line"], role=g["role"],
                 affects=g["affects"], buying=g["buying"], levels=g["levels"])
    return s.messages([card, s.row([s.button("다른 부품 보기", "guide_menu"),
                                    s.button("이제 추천받기", "set_mode", {"mode": "laptop"}, variant="primary")])])


def spec_cards(items, note=None):
    """다나와 사양 자료에서 찾은 부품 카드(핵심 사양 표). 가격은 자료에 없다."""
    from .specs import key_rows
    s = Surface()
    kids = [s.add("Heading", text="찾은 부품 사양", sub=note or "다나와 인기순 자료 기준이에요. 가격은 이 자료에 없어서 ‘가격 비교’에서 확인해 주세요.")]
    for d in items:
        rows = key_rows(d)
        kids.append(s.card(s.col([
            s.add("Heading", text=d["title"], sub=f"{d['category']} · 다나와 인기 {d['rank']}위", variant="section"),
            *([s.add("ProductPhoto", url=d["image"], alt=d["title"])] if d["category"] == "케이스" and str(d.get("image", "")).startswith("https://img.danuri.io/") else []),    # 사진은 PC 케이스만
            s.add("CompareTable", columns=["사양"], rows=[{"label": r["label"], "values": [r["value"]]} for r in rows])])))
    kids.append(s.row([s.button("PC 맞추기", "set_mode", {"mode": "build"}, variant="primary"), s.button("부품 쉽게 알아보기", "guide_menu")]))
    return s.messages(kids)


def no_result(profile, why):
    s = Surface()
    return s.messages([
        s.add("InfoAlert", title="맞는 후보를 찾지 못했어요", message=why, tone="warning"),
        s.row([s.button("예산 다시 정하기", "ask_budget", variant="primary"),
               s.button("용도 다시 고르기", "ask_usage")]),
    ])


# ---------- PC 조립 ----------
def build_view(build, profile, note=None, before=None):
    s = Surface()
    P = parts_of(build)
    budget = profile.get("budget_man")
    kids = [s.add("Heading", text="PC 조립 견적" + (f" · 예산 {budget}만원" if budget else ""),
                  sub=note or "부품 옆 ‘바꾸기’로 호환되는 다른 부품을 고를 수 있어요.")]
    if before is not None and before != build:
        kids += change_result(s, before, build, profile)
    issues = check_build(build)
    st = status_of(build)
    miss = missing(build)
    kids.append(s.add("CompatBadge", status=st if not miss else "warn",
                      text={"ok": "모든 부품이 호환돼요", "warn": "주의할 점이 있어요",
                            "error": "호환되지 않는 부품이 있어요"}[st] if not miss
                      else "아직 고르지 않은 부품이 있어요: " + ", ".join(CAT_LABEL[c] for c in miss)))
    for i in issues:
        kids.append(s.add("InfoAlert", message=i["msg"], tone="error" if i["level"] == "error" else "warning"))
    tot = total(build)
    if budget and tot > budget * 10000 * 1.1:
        kids.append(s.add("InfoAlert", tone="warning",
                          message=f"예산보다 {tot - budget * 10000:,}원 초과예요."))
    titles = [t for t in (profile.get("titles") or []) if t in GAME_BY_ID]
    if titles and P:                       # 고른 작업이 이 구성으로 어느 정도 돌아가는지 (내 PC와의 비교는 말로 요청했을 때만 보여 준다)
        tg = profile.get("target")
        rows = pcfit.evaluate_all(build, titles, None, tg)
        n_ok = sum(r["status"] == "rec" for r in rows)
        cap = pcfit.target_caption(tg)
        kids.append(s.add("RunGuide", title="내 게임·AI, 이 PC로는?" + (f" · {cap} 기준" if cap else ""), rows=rows,
                          summary=f"{len(rows)}개 중 {n_ok}개를 쾌적하게 즐길 수 있어요", compare=False))
        if profile.get("my_pc"):
            kids.append(s.text("내 PC와 비교하려면 ‘내 PC랑 맞춘 PC 비교해줘’라고 말해 보세요.", "caption"))
    cards = []
    no_gpu = "gpu" not in build and can_skip_gpu(build)    # 내장그래픽으로 쓰는 구성
    for c in CATS:
        p = P.get(c)
        if p:
            bad = [i for i in issues if c in i["cats"]]
            cst = "error" if any(i["level"] == "error" for i in bad) else ("warn" if bad else "ok")
            cards.append(s.add("PartCard", category=CAT_LABEL[c], name=p["name"], price=p["price_krw"],
                               spec=p["spec"], status=cst, actionLabel="바꾸기", **case_image(c, p["id"]),
                               action={"event": {"name": "change_part", "context": {"category": c}}}))
        elif c == "gpu" and no_gpu:                        # 다시 넣을 수 있게 그래픽카드 칸은 남겨 둔다
            cards.append(s.add("PartCard", category=CAT_LABEL[c], name=NO_GPU_NAME, price=0, spec="CPU 내장그래픽 사용",
                               status="ok", free=True, actionLabel="바꾸기",
                               action={"event": {"name": "change_part", "context": {"category": c}}}))
        else:
            cards.append(s.add("PartCard", category=CAT_LABEL[c], name="미선택", price=0, spec="",
                               status="warn", actionLabel="고르기",
                               action={"event": {"name": "change_part", "context": {"category": c}}}))
    kids.append(s.add("Section", title=f"구성 부품 {len(cards) - no_gpu}개 보기 · 바꾸기", children=[s.list(cards)], collapsed=True))   # 길어지지 않게 접어 둔다
    kids.append(s.add("Heading", text="가격", variant="section"))
    kids.append(s.add("PriceSummary", title="부품 합계", currency="KRW", total=tot,
                      items=[{"label": f"{CAT_LABEL[c]} · {p['name']}", "amount": p["price_krw"]}
                             for c, p in P.items()]))
    acts = []
    if st != "error" and not miss:
        acts.append(s.button("견적 확정", "finalize", variant="primary"))
    acts.append(s.button("부품별로 다시 고르기", "start_wizard", {"reuse": True, "budget": profile.get("budget_man") or 150}))
    acts.append(s.button("최저가 비교", "price_compare"))
    acts.append(s.button("처음으로", "restart"))
    kids.append(s.row(acts))
    return s.messages(kids)


def case_image(cat, pid):
    """케이스 카드에만 '모양 그림' id를 붙인다. 그림은 빈 케이스 모양일 뿐이고, 부품이 조립된 완성 PC 모습은 만들지 않는다."""
    return {"image": pid} if cat == "case" else {}


def wizard_view(build, profile, step, note=None):
    """PC를 부품별로 하나씩 고르는 화면: 진행 단계 + 지금까지 고른 부품 + 이번 단계 후보(호환·게임 영향·예산 표시)"""
    s = Surface()
    cat = CATS[step]
    label = CAT_LABEL[cat]
    titles = [t for t in (profile.get("titles") or []) if t in GAME_BY_ID]
    budget = (profile.get("budget_man") or 0) * 10000
    kids = [s.add("Heading", text="부품별로 맞추기",
                  sub="고른 부품과 호환되는 것만 먼저 보여드려요. 나머지는 ‘추천으로 채우기’로 한 번에 정할 수도 있어요.")]
    if note:
        kids.append(s.add("InfoAlert", message=note, tone="warning"))
    kids.append(s.add("Stepper", index=step + 1, count=len(CATS),
                      steps=[{"label": CAT_LABEL[c], "state": "done" if i < step else ("cur" if i == step else "todo")}
                             for i, c in enumerate(CATS)]))
    P = parts_of(build)
    rows = []
    for i, c in enumerate(CATS):
        if c in P:
            rows.append({"category": CAT_LABEL[c], "name": P[c]["name"], "price": P[c]["price_krw"],
                         "action": {"event": {"name": "wizard_goto", "context": {"step": i}}}})
        elif c == "gpu" and step > i:
            rows.append({"category": CAT_LABEL[c], "name": "내장그래픽 사용", "price": 0,
                         "action": {"event": {"name": "wizard_goto", "context": {"step": i}}}})
    if rows:
        kids.append(s.add("ChosenParts", rows=rows, subtotal=total(build), remaining=(budget - total(build)) if budget else None))
    kids.append(s.add("Heading", variant="section", text=f"{label}를 골라 주세요",
                      sub="내 게임을 쾌적하게 돌리는 순서로 보여드려요." if titles else "호환되는 순서로 보여드려요."))
    cards = []
    for o in wizard.options(build, cat, profile, step):
        extra = ({"free": True} if o["id"] == wizard.GPU_NONE else {}) | case_image(cat, o["id"])
        cards.append(s.add("PartCard", category=label, name=o["name"], price=o["price"], spec=o["spec"], status=o["status"],
                           tag=o["tag"], notes=[{"tone": t, "text": x} for t, x in o["notes"]], disabled=o["disabled"],
                           actionLabel="고를 수 없어요" if o["disabled"] else "이걸로 선택",
                           action={"event": {"name": "wizard_pick", "context": {"id": o["id"]}}}, **extra))
    kids.append(s.list(cards))
    acts = ([s.button("이전 부품", "wizard_back")] if step > 0 else []) + [s.button("나머지는 추천으로 채우기", "wizard_auto")]
    kids.append(s.row(acts))
    return s.messages(kids)


def price_setup_view():
    """쇼핑 API 키가 없을 때: 가격을 만들어 내지 않고 설정 방법을 안내한다."""
    s = Surface()
    return s.messages([
        s.add("InfoAlert", title="실제 가격 비교에는 쇼핑 API 키가 필요해요", tone="info",
              message="ReefAPI에서 키를 발급받아 서버의 .env에 REEFAPI_KEY로 저장한 뒤 서버를 다시 시작하세요. "
                      "지금 견적에 표시된 금액은 참고용이에요."),
        s.row([s.button("예시 가격 보기", "price_example", variant="primary"), s.button("구성 보기", "show_build")])])


def price_example_view(build):
    rows = []
    for category, part in parts_of(build).items():
        price = part["price_krw"]
        if price <= 0:
            continue
        offers = [{"mall": f"예시 판매처 {label}", "price": price + offset}
                  for label, offset in (("A", 0), ("B", 7000), ("C", 15000))]
        rows.append({"category": category, "name": part["name"], "best": price, "status": "ok", "offers": offers})
    return price_view(build, {"rows": rows, "found": len(rows), "count": len(parts_of(build)),
                             "total": sum(row["best"] for row in rows), "errors": []}, example=True)


def price_view(build, res, example=False):
    """부품별 최저가(쇼핑 검색 결과) 비교"""
    s = Surface()
    kids = [s.add("Heading", text="부품 가격 비교 · 예시" if example else "부품 최저가 비교",
                  sub="현재 구성으로 가격 비교 방법을 미리 볼 수 있어요. 판매처와 금액은 예시예요." if example
                  else "다나와를 통해 조회한 카드 결제 가능 판매가예요. 배송비는 제외되며 모델과 결제 금액은 판매처에서 확인하세요.")]
    for err in res["errors"]:
        kids.append(s.add("InfoAlert", message=err, tone="error"))
    empty = not example and not res["found"]
    if empty:                      # 실제 가격을 못 받았으면 예시 화면 버튼을 맨 위에 바로 보여 준다
        kids.append(s.row([s.button("예시 가격 화면 보기", "price_example", variant="primary")]))
    rows = [dict(r, label=CAT_LABEL.get(r["category"], r["category"])) for r in res["rows"]]
    kids.append(s.add("PriceCompare", rows=rows, found=res["found"], count=res["count"], total=res["total"],
                      reference=total(build), example=example))
    actions = [s.button("실시간 가격 조회" if example else "다시 조회", "price_compare"),
               s.button("구성 보기", "show_build")]
    if not example and not empty:
        actions.insert(0, s.button("예시 가격 보기", "price_example", variant="primary"))
    kids.append(s.row(actions))
    return s.messages(kids)


# ---------- 부품을 바꾸면 달라지는 것 ----------
_LEVELS = (("gpu", "그래픽 성능"), ("vram", "그래픽 메모리"), ("cpu", "CPU 성능"), ("ram", "메모리"))
_STATUS_ORDER = {"low": 0, "min": 1, "rec": 2}


def price_delta(before, after, profile):
    """바꾸면 총액이 얼마가 되고 얼마나 달라지는지, 예산 대비 남거나 넘는 금액 -> (tone, 문구)"""
    new, delta = total(after), total(after) - total(before)
    text = f"총액 {new:,}원 ({delta:+,}원)" if delta else f"총액 {new:,}원 (변동 없음)"
    budget = (profile.get("budget_man") or 0) * 10000
    if not budget:
        return "ok", text
    left = budget - new
    return ("ok", f"{text} · 예산 {left:,}원 남음") if left >= 0 else ("warn", f"{text} · 예산 {-left:,}원 초과")


def performance_delta(before, after, profile):
    """부품을 바꿨을 때의 성능 변화(추정 단계와 고른 게임·AI의 실행 정도) -> [(tone, 문구)]"""
    old, new = pcfit.player(before), pcfit.player(after)
    out = []
    for key, label in _LEVELS:
        a, b = old[key], new[key]
        if a == b:
            continue
        if key in ("ram", "vram"):
            text = f"{label} {a}GB → {b}GB"
        else:
            text = f"{label} 단계 {a} → {b} (추정, 최고 5)"
        out.append(("ok" if b > a else "warn", ("▲ " if b > a else "▼ ") + text))
    if not out:
        swapped = [c for c in ("cpu", "gpu", "ram") if before.get(c) != after.get(c)]
        out.append(("ok", "성능 단계는 같아요(추정)" if swapped else "게임·AI 실행 판정에는 영향이 없는 부품이에요"))
    titles = [t for t in (profile.get("titles") or []) if t in GAME_BY_ID]
    if titles:
        target = profile.get("target")
        pairs = zip(pcfit.evaluate_all(before, titles, None, target), pcfit.evaluate_all(after, titles, None, target))
        changed = [(a, b) for a, b in pairs if a["status"] != b["status"]]
        for a, b in changed[:3]:
            better = _STATUS_ORDER[b["status"]] > _STATUS_ORDER[a["status"]]
            out.append(("ok" if better else "warn", f"{b['name']}: {a['label']} → {b['label']}"))
        if len(changed) > 3:
            out.append(("ok", f"그 밖에 {len(changed) - 3}개의 실행 정도도 달라져요"))
        if not changed:
            out.append(("ok", f"고른 게임·AI {len(titles)}개의 실행 정도는 같아요"))
    return out


def change_result(s, before, after, profile):
    """방금 바꾼 부품의 전후 비교(견적 화면 맨 위)"""
    old, new = parts_of(before), parts_of(after)
    swapped = [c for c in CATS if before.get(c) != after.get(c)]
    kids = [s.add("Heading", variant="section", text="바꾼 결과")]
    for c in swapped:
        kids.append(s.text(f"{CAT_LABEL[c]}: {old[c]['name'] if c in old else '없음'} → {new[c]['name'] if c in new else '없음'}"))
    for tone, text in [price_delta(before, after, profile)] + performance_delta(before, after, profile):
        kids.append(s.add("InfoAlert", message=text, tone="warning") if tone == "warn" else s.text(text, "caption"))
    return kids


NO_GPU_NAME = "그래픽카드 없이 (내장그래픽)"


def can_skip_gpu(build):
    cpu = parts_of(build).get("cpu")
    return bool(cpu and cpu["igpu"])


def part_options(build, cat, profile=None):
    s = Surface()
    profile = profile or {}
    titles = [t for t in (profile.get("titles") or []) if t in GAME_BY_ID]
    kids = [s.add("Heading", text=f"{CAT_LABEL[cat]} 고르기",
                  sub="지금 구성과 비교한 가격 차이와 성능 변화를 함께 보여드려요."
                      + ("" if titles else " 게임·AI를 고르면 실행 정도 변화도 보여요."))]
    cands = [p for p in PARTS if p["category"] == cat]
    order = {"ok": 0, "warn": 1, "error": 2}
    ranked = sorted(cands, key=lambda p: (order[part_status_in(build, cat, p["id"])], p["price_krw"]))
    shown = ranked[:7]
    current = next((p for p in cands if p["id"] == build.get(cat)), None)
    if current and current not in shown:                # 비교 기준인 지금 부품은 항상 보여 준다
        shown = shown[:6] + [current]
    cards = []
    if cat == "gpu" and can_skip_gpu(build):               # 내장그래픽이 있는 CPU만 그래픽카드 없이 갈 수 있다
        using = "gpu" not in build
        after = {k: v for k, v in build.items() if k != "gpu"}
        notes = [("ok", "지금 구성이에요 (비교 기준)")] if using else [price_delta(build, after, profile)] + performance_delta(build, after, profile)
        cards.append(s.add("PartCard", category=CAT_LABEL[cat], name=NO_GPU_NAME, price=0, spec="CPU 내장그래픽 사용",
                           status="ok", free=True, disabled=using, actionLabel="현재 구성에 포함" if using else "선택",
                           notes=[{"tone": t, "text": x} for t, x in notes],
                           action={"event": {"name": "pick_part", "context": {"category": cat, "id": wizard.GPU_NONE}}}))
    for p in shown:
        status = part_status_in(build, cat, p["id"])
        after = {**build, cat: p["id"]}
        if p is current:
            notes = [("ok", "지금 구성이에요 (비교 기준)")]
        else:
            notes = [price_delta(build, after, profile)] + performance_delta(build, after, profile)
            problem = next((i["msg"] for i in check_build(after) if i["level"] == "error" and cat in i["cats"]), None)
            if problem:                                 # 성능·가격은 보여 주되, 다른 부품도 바꿔야 쓸 수 있음을 알린다
                notes.append(("error", problem))
        cards.append(s.add("PartCard", category=CAT_LABEL[cat], name=p["name"], price=p["price_krw"], spec=p["spec"],
                           status=status, actionLabel="선택", notes=[{"tone": t, "text": x} for t, x in notes],
                           **case_image(cat, p["id"]),
                           action={"event": {"name": "pick_part", "context": {"category": cat, "id": p["id"]}}}))
    kids.append(s.list(cards))
    kids.append(s.button("취소", "show_build"))
    return s.messages(kids)


# ---------- 견적서 ----------
def quote(items, tot, kind, profile):
    s = Surface()
    kids = [s.add("Heading", text="견적서", sub="노트북 견적" if kind == "laptop" else "PC 조립 견적"),
            s.add("PriceSummary", title="항목", currency="KRW", total=tot, items=items,
                  exportTitle="노트북 견적서" if kind == "laptop" else "조립 PC 견적서")]
    budget = profile.get("budget_man")
    if budget:
        diff = budget * 10000 - tot
        kids.append(s.add("CompatBadge", status="ok" if diff >= 0 else "warn",
                          text=f"예산보다 {abs(diff):,}원 " + ("남아요" if diff >= 0 else "초과예요")))
    kids.append(s.text("데모 데이터 기준 가격이며 실제 구매가와 다를 수 있어요.", "caption"))
    kids.append(s.row([s.button("구매했어요 (내 컴퓨터로 저장)", "mark_purchased", variant="primary")]
                      + ([s.button("최저가 비교", "price_compare")] if kind == "build" else [])
                      + [s.button("처음부터 다시", "restart")]))
    return s.messages(kids)
