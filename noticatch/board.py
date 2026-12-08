"""동아대 컴퓨터공학과 공지 게시판 HTML 파서 (표준 라이브러리만 사용).

네트워크 접근은 하지 않는다. 받아 온 HTML 문자열만 해석한다.
목록: table.bdListTbl 의 행, 상세: div.bdViewCont 의 본문.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin

BOARD_URL = "https://computer.donga.ac.kr/computer/CMS/Board/Board.do"
_VOID = {"br", "img", "hr", "input", "meta", "link", "wbr"}  # 닫는 태그가 없는 요소


@dataclass(frozen=True)
class BoardItem:
    title: str
    posted: date | None
    url: str
    pinned: bool


def _parse_date(text: str) -> date | None:
    parts = text.strip().split(".")
    if len(parts) < 3:
        return None
    try:
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return None


class _ListParser(HTMLParser):
    def __init__(self, base: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base = base
        self.items: list[BoardItem] = []
        self._in_row = False
        self._pinned = False
        self._href: str | None = None
        self._cell: str | None = None
        self._title: list[str] = []
        self._date: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "tr":
            self._in_row, self._pinned = True, "isnotice" in classes
            self._href, self._title, self._date = None, [], []
        elif self._in_row and tag == "a" and self._cell == "subject" and self._href is None:
            self._href = a.get("href")
        elif self._in_row and tag == "td":
            self._cell = next((c for c in classes if c in ("subject", "date")), None)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td":
            self._cell = None
        elif tag == "tr" and self._in_row:
            self._in_row = False
            title = " ".join("".join(self._title).split())
            if self._href and title:
                self.items.append(
                    BoardItem(
                        title=title,
                        posted=_parse_date("".join(self._date)),
                        url=urljoin(self.base, self._href),
                        pinned=self._pinned,
                    )
                )

    def handle_data(self, data: str) -> None:
        if not self._in_row:
            return
        if self._cell == "subject" and self._href is not None:
            self._title.append(data)
        elif self._cell == "date":
            self._date.append(data)


def parse_list(html: str, base: str = BOARD_URL) -> list[BoardItem]:
    parser = _ListParser(base)
    parser.feed(html)
    return parser.items


class _BodyParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = (dict(attrs).get("class") or "").split()
        if self._depth:
            if tag in ("br", "p", "div", "li", "tr"):
                self.parts.append("\n")
            if tag not in _VOID:
                self._depth += 1
        elif tag == "div" and "bdViewCont" in classes:
            self._depth = 1

    def handle_endtag(self, tag: str) -> None:
        if self._depth and tag not in _VOID:
            self._depth -= 1

    def handle_data(self, data: str) -> None:
        if self._depth:
            self.parts.append(data)


def parse_view_body(html: str) -> str:
    """상세 페이지에서 본문 텍스트만 꺼낸다. 본문이 없으면 빈 문자열."""
    parser = _BodyParser()
    parser.feed(html)
    lines = (" ".join(line.split()) for line in "".join(parser.parts).splitlines())
    return "\n".join(line for line in lines if line)
