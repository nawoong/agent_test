"""화면(HTML)에서 유저가 보는 것만 뽑는다 — 글(줄) · 순서 · 링크 · 이미지 크기.

태그 이름 · class · 속성 같은 HTML의 세부는 담지 않는다. 블록 요소(p · div · li …)가 줄을 나누고
인라인 요소(a · span · b …)는 줄을 잇는다. 그래서 span을 div로 바꾸는 정도의 수정에는 결과가 바뀌지 않는다.

영역(region)은 화면의 큰 덩어리다: banner(머리) · menu(위 메뉴) · breadcrumb · main(본문) · footer · alert(안내 글).
"""
import posixpath
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())
BLOCK = frozenset(
    "address article aside blockquote body button caption dd details dl dt fieldset figcaption figure "
    "footer form h1 h2 h3 h4 h5 h6 header hr html li main nav ol option p pre section select table "
    "tbody td textarea tfoot th thead tr ul div br".split()
)
HEADINGS = frozenset("h1 h2 h3 h4 h5 h6".split())


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def _stem(src):
    """이미지 주소에서 원본 파일 이름(확장자 · 변환 이름 앞)만."""
    name = posixpath.basename(urlsplit(src or "").path)
    return name.split(".")[0]


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class _Observer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []  # [(tag, attrs)]
        self.regions = [("page", -1)]  # (이름, 시작한 스택 위치)
        self.data = {}
        self.buf = {}
        self.caps = []  # 열려 있는 수집: 링크 · 제목 · 단추 · 선택지
        self.in_head = False
        self.script = None
        self.title = None
        self.description = ""
        self.forms = []
        self.open_forms = []
        self.buttons = []
        self.scripts = []
        self.inline_scripts = []
        self.iframes = []

    # -- 영역 ---------------------------------------------------------
    def _name(self):
        return self.regions[-1][0]

    def _region(self, name):
        return self.data.setdefault(name, {"lines": [], "links": [], "headings": [], "images": []})

    def _flush(self):
        name = self._name()
        chunks = self.buf.pop(name, [])
        text = norm("".join(chunks))
        if text:
            self._region(name)["lines"].append(text)

    def _boundary(self):
        self._flush()
        for cap in self.caps:
            cap["chunks"].append(" ")

    def _region_of(self, tag, a):
        if tag == "main":
            return "main"
        if tag == "footer" and self._name() == "page":  # 본문 안의 <footer>(인용의 출처 등)는 쪽 푸터가 아니다
            return "footer"
        if a.get("role") == "banner":
            return "banner"
        if a.get("role") == "alertdialog":
            return "alert"
        if tag == "nav" and a.get("id") == "main-navigation":
            return "menu"
        if tag == "nav" and a.get("aria-label") == "breadcrumb":
            return "breadcrumb"
        return None

    # -- 시작 ---------------------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = {k: (v if v is not None else "") for k, v in attrs}
        if tag == "head":
            self.in_head = True
        if tag == "title":
            self.title = []
        if tag == "meta" and a.get("name") == "description":
            self.description = norm(a.get("content", ""))
        if tag == "script":
            if a.get("src"):
                self.scripts.append(posixpath.basename(urlsplit(a["src"]).path))
            else:
                self.script = []
        if tag == "iframe" and a.get("src"):
            self.iframes.append(a["src"])
        if self.in_head or self.script is not None:
            if tag not in VOID:
                self.stack.append((tag, a))
            return

        if tag in BLOCK:
            self._boundary()
        if tag == "img":
            self._region(self._name())["images"].append(
                {"stem": _stem(a.get("src")), "width": _int(a.get("width")), "height": _int(a.get("height"))}
            )
        if tag in ("input", "select", "textarea") and self.open_forms and a.get("type") != "hidden":  # 숨은 칸(CSRF 등)은 보이지 않는다
            control = {"tag": tag, "name": a.get("name", ""), "type": a.get("type", ""),
                       "value": a.get("value", ""), "placeholder": a.get("placeholder", ""),
                       "label": a.get("aria-label", ""), "required": "required" in a}
            if tag != "input":
                control.pop("type")
            if tag == "select":
                control["options"] = []
            self.open_forms[-1]["controls"].append(control)
        if "data-toggle" in a:
            for cap in reversed(self.caps):
                if cap["kind"] in ("a", "button"):
                    cap["toggle"] = a["data-toggle"]
                    break
        if tag in VOID:
            return

        self.stack.append((tag, a))
        index = len(self.stack) - 1
        name = self._region_of(tag, a)
        if name:
            self._flush()
            self.regions.append((name, index))
        if tag == "form":
            form = {"action": a.get("action", ""), "method": a.get("method", "get").lower(),
                    "role": a.get("role", ""), "controls": []}
            self.forms.append(form)
            self.open_forms.append(form)
        if tag == "a":
            self.caps.append({"kind": "a", "index": index, "href": a.get("href"), "chunks": [], "toggle": "",
                              "region": self._name(), "depth": self._list_depth(), "li": self._li_class()})
        elif tag in HEADINGS:
            self.caps.append({"kind": "h", "index": index, "level": int(tag[1]), "chunks": []})
        elif tag == "button":
            self.caps.append({"kind": "button", "index": index, "chunks": [], "toggle": a.get("data-toggle", ""),
                              "label": a.get("aria-label", ""), "target": a.get("data-target", ""),
                              "type": a.get("type", "")})
        elif tag == "option":
            self.caps.append({"kind": "option", "index": index, "chunks": [], "selected": "selected" in a})

    def _list_depth(self):
        start = self.regions[-1][1] + 1
        return sum(1 for tag, _ in self.stack[start:] if tag in ("ul", "ol"))

    def _li_class(self):
        for tag, a in reversed(self.stack):
            if tag == "li":
                return a.get("class", "").split()
        return []

    # -- 끝 -----------------------------------------------------------
    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            text = norm("".join(self.script))
            if text:
                self.inline_scripts.append(text)
            self.script = None
        if tag == "title" and self.title is not None:
            self.title = norm("".join(self.title))
            self.stack_pop_if("title")
            return
        if tag == "head":
            self.in_head = False
        if tag in VOID:
            return
        position = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                position = i
                break
        if position is None:
            return
        while len(self.stack) > position:
            self._close(len(self.stack) - 1)
            self.stack.pop()

    def stack_pop_if(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def _close(self, index):
        tag = self.stack[index][0]
        if self.in_head or self.script is not None:
            return
        if tag in BLOCK:
            self._boundary()
        while self.caps and self.caps[-1]["index"] >= index:
            self._finish(self.caps.pop())
        if self.regions[-1][1] == index:
            self._flush()
            self.regions.pop()
        if tag == "form" and self.open_forms:
            self.open_forms.pop()

    def _finish(self, cap):
        text = norm("".join(cap["chunks"]))
        kind = cap["kind"]
        if kind == "a" and cap["href"] is not None:
            link = {"text": text, "href": cap["href"]}
            if cap["region"] == "menu":
                link.update(depth=cap["depth"], active="active" in cap["li"], toggle=cap["toggle"])
            self._region(cap["region"])["links"].append(link)
        elif kind == "h":
            self._region(self._name())["headings"].append({"level": cap["level"], "text": text})
        elif kind == "button":
            self.buttons.append({"text": text, "label": cap["label"], "toggle": cap["toggle"],
                                 "target": cap["target"], "type": cap["type"]})
        elif kind == "option" and self.open_forms:
            for control in reversed(self.open_forms[-1]["controls"]):
                if control["tag"] == "select":
                    control["options"].append(text)
                    break

    # -- 글 -----------------------------------------------------------
    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)
            return
        if self.title is not None and isinstance(self.title, list):
            self.title.append(data)
            return
        if self.in_head:
            return
        self.buf.setdefault(self._name(), []).append(data)
        for cap in self.caps:
            cap["chunks"].append(data)


def observe(html):
    """HTML 한 쪽에서 유저가 보는 것을 뽑는다. 결과는 JSON으로 쓸 수 있는 값이다."""
    parser = _Observer()
    parser.feed(html)
    parser.close()
    for name in list(parser.buf):
        parser.regions.append((name, 10 ** 6))
        parser._flush()
        parser.regions.pop()
    regions = {name: value for name, value in parser.data.items() if any(value.values())}
    return {
        "title": parser.title if isinstance(parser.title, str) else "",
        "description": parser.description,
        "regions": regions,
        "forms": parser.forms,
        "buttons": parser.buttons,
        "scripts": parser.scripts,
        "iframes": parser.iframes,
        "inline_scripts": parser.inline_scripts,
    }


def region(observed, name):
    """영역 하나(없으면 빈 영역)."""
    return observed["regions"].get(name, {"lines": [], "links": [], "headings": [], "images": []})
