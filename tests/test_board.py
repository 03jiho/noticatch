from datetime import date
from pathlib import Path

from noticatch.board import BOARD_URL, parse_list, parse_view_body
from noticatch.deadlines import extract_deadline

FIX = Path(__file__).parent / "fixtures"


def test_parse_list_reads_title_date_url_and_pinned():
    items = parse_list((FIX / "board_list.html").read_text(encoding="utf-8"))
    assert len(items) == 2  # 제목 없는 행은 건너뛴다
    first, second = items
    assert first.pinned and first.title == "2026학년도 2학기 기말 강의평가 실시 안내"
    assert first.posted == date(2026, 11, 25)
    assert first.url == f"{BOARD_URL}?mCode=MN044&mode=view&mgr_seq=496&board_seq=8520350"
    assert not second.pinned and second.title.startswith("[장학]")


def test_bad_date_becomes_none():
    html = '<table><tr><td class="subject"><a href="?a=1">제목</a></td><td class="date">날짜없음</td></tr></table>'
    assert parse_list(html)[0].posted is None
    html = html.replace("날짜없음", "2026.13.40")
    assert parse_list(html)[0].posted is None


def test_parse_view_body_keeps_only_body_text():
    body = parse_view_body((FIX / "board_view.html").read_text(encoding="utf-8"))
    assert "12월 19일(금)까지" in body
    assert "첨부 파일" not in body
    assert "\n" in body


def test_body_text_feeds_the_deadline_extractor():
    body = parse_view_body((FIX / "board_view.html").read_text(encoding="utf-8"))
    assert extract_deadline(body, date(2026, 12, 8)) == date(2026, 12, 19)


def test_view_without_body_is_empty():
    assert parse_view_body("<div>없음</div>") == ""
