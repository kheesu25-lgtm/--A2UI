"""A2UI v1.0 메시지 빌더. 에이전트(서버)가 화면을 'JSON 메시지'로 설명한다.
메시지: createSurface -> updateComponents(평평한 목록 + id 참조, root 필수) -> updateDataModel
"""
import itertools, time

VERSION = "1.0"
CATALOG_ID = "https://laptop-quote.local/catalogs/laptop/v1/catalog.json"
_seq = itertools.count(1)


def path(p):
    """데이터 바인딩 {"@path": "/x"}"""
    return {"@path": p}


class Surface:
    def __init__(self, prefix="s"):
        self.sid = f"{prefix}{int(time.time() * 1000)}_{next(_seq)}"
        self.comps = []
        self.data = {}
        self._n = 0

    def add(self, component, **props):
        self._n += 1
        cid = f"{component[:4].lower()}{self._n}"
        self.comps.append({"id": cid, "component": component, **props})
        return cid

    # 기본 카탈로그
    def text(self, s, variant="body"):
        return self.add("Text", text=s, variant=variant)

    def col(self, children, **kw):
        return self.add("Column", children=children, **kw)

    def row(self, children, **kw):
        return self.add("Row", children=children, **kw)

    def list(self, children, direction="vertical"):
        return self.add("List", children=children, direction=direction)

    def card(self, child):
        return self.add("Card", child=child)

    def divider(self):
        return self.add("Divider")

    def button(self, label, name, context=None, user_message=None, variant="default"):
        t = self.text(label)
        ev = {"name": name}
        if context:
            ev["context"] = context
        if user_message:
            ev["userMessage"] = user_message
        return self.add("Button", child=t, variant=variant, action={"event": ev})

    def messages(self, root_children):
        comps = self.comps + [{"id": "root", "component": "Column", "children": root_children}]
        return [
            {"version": VERSION, "createSurface": {"surfaceId": self.sid, "catalogId": CATALOG_ID}},
            {"version": VERSION, "updateComponents": {"surfaceId": self.sid, "components": comps}},
            {"version": VERSION, "updateDataModel": {"surfaceId": self.sid, "path": "/", "value": self.data}},
        ]
