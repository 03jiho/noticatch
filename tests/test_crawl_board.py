import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import crawl_board  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
LIST_HTML = (FIX / "board_list.html").read_text(encoding="utf-8")
VIEW_HTML = (FIX / "board_view.html").read_text(encoding="utf-8")
TODAY = date(2026, 12, 8)


def no_sleep(_seconds: float) -> None:
    pass


def make_fetch(calls: list[str], fail: set[str] | None = None):
    def fetch(url: str) -> str:
        calls.append(url)
        if fail and url in fail:
            raise crawl_board.FetchError(url)
        return VIEW_HTML if "mode=view" in url else LIST_HTML

    return fetch


def test_crawl_reads_new_posts_and_extracts_candidate():
    calls: list[str] = []
    items = crawl_board.crawl(make_fetch(calls), TODAY, [], no_sleep)
    assert len(items) == 2
    assert calls[0] == crawl_board.LIST_URL and len(calls) == 4  # 목록 2페이지 + 새 글 2건
    assert {i["candidate"] for i in items} == {"2026-12-19"}
    by_pinned = {i["pinned"]: i for i in items}
    assert by_pinned[False]["evidence"].startswith("[장학]")  # 제목에 날짜가 있으면 제목이 근거
    assert "12월 19일" in by_pinned[True]["evidence"]  # 제목에 없으면 본문 줄이 근거
    assert items[0]["posted"] >= items[1]["posted"]  # 최신순
    assert "bdViewCont" not in json.dumps(items, ensure_ascii=False)  # 원문 통째로 저장하지 않는다


def test_already_known_posts_are_not_requested_again():
    first = crawl_board.crawl(make_fetch([]), TODAY, [], no_sleep)
    calls: list[str] = []
    again = crawl_board.crawl(make_fetch(calls), TODAY, first, no_sleep)
    assert calls == [crawl_board.LIST_URL, f"{crawl_board.LIST_URL}&page=2"]
    assert again == first


def test_failed_detail_is_skipped_not_stored():
    listing = crawl_board.parse_list(LIST_HTML)
    calls: list[str] = []
    items = crawl_board.crawl(make_fetch(calls, {listing[0].url}), TODAY, [], no_sleep)
    assert [i["url"] for i in items] == [listing[1].url]
    assert calls.count(listing[0].url) == crawl_board.ATTEMPTS  # 재시도는 상한만큼만


def test_list_failure_raises():
    with pytest.raises(crawl_board.FetchError):
        crawl_board.crawl(make_fetch([], {crawl_board.LIST_URL}), TODAY, [], no_sleep)


def test_new_posts_per_run_are_capped(monkeypatch):
    monkeypatch.setattr(crawl_board, "MAX_NEW", 1)
    assert len(crawl_board.crawl(make_fetch([]), TODAY, [], no_sleep)) == 1


def test_find_candidate_prefers_title_then_body():
    assert crawl_board.find_candidate("신청 ~12.20(일)까지", "본문 12월 25일", TODAY)[0] == date(2026, 12, 20)
    assert crawl_board.find_candidate("제목만", "안내", TODAY) == (None, "")


def test_render_and_load_roundtrip(tmp_path):
    items = crawl_board.crawl(make_fetch([]), TODAY, [], no_sleep)
    path = tmp_path / "board.json"
    path.write_text(crawl_board.render(items, datetime(2026, 12, 8, tzinfo=UTC)), encoding="utf-8")
    assert crawl_board.load_known(path) == items
    assert crawl_board.load_known(tmp_path / "none.json") == []


def test_main_stops_when_disabled(tmp_path, monkeypatch, capsys):
    flag = tmp_path / "CRAWL_DISABLED"
    flag.write_text("", encoding="utf-8")
    monkeypatch.setattr(crawl_board, "DISABLE_FLAG", flag)
    monkeypatch.setattr(crawl_board, "http_fetch", lambda url: pytest.fail("요청하면 안 된다"))
    assert crawl_board.main() == 0
    assert "수집하지 않는다" in capsys.readouterr().out


def test_main_exit_code_2_when_list_unreachable(tmp_path, monkeypatch):
    monkeypatch.setattr(crawl_board, "DISABLE_FLAG", tmp_path / "none")
    monkeypatch.setattr(crawl_board, "OUT", tmp_path / "board.json")
    monkeypatch.setattr(crawl_board, "DELAY_SECONDS", 0)

    def boom(url: str) -> str:
        raise crawl_board.FetchError("blocked")

    monkeypatch.setattr(crawl_board, "http_fetch", boom)
    assert crawl_board.main() == 2
    assert not (tmp_path / "board.json").exists()


def test_main_writes_only_when_changed(tmp_path, monkeypatch):
    out = tmp_path / "data" / "board.json"
    monkeypatch.setattr(crawl_board, "DISABLE_FLAG", tmp_path / "none")
    monkeypatch.setattr(crawl_board, "OUT", out)
    monkeypatch.setattr(crawl_board, "DELAY_SECONDS", 0)
    monkeypatch.setattr(crawl_board, "http_fetch", make_fetch([]))
    assert crawl_board.main() == 0
    first = out.read_text(encoding="utf-8")
    assert crawl_board.main() == 0
    assert out.read_text(encoding="utf-8") == first  # 변경 없으면 갱신 시각도 그대로


def test_old_posts_are_skipped_and_pruned():
    calls: list[str] = []
    far_future = date(2027, 6, 1)  # fixture 글(2026-11~12)이 모두 90일보다 오래됨
    assert crawl_board.crawl(make_fetch(calls), far_future, [], no_sleep) == []
    assert calls[0] == crawl_board.LIST_URL and all("view" not in c for c in calls)  # 본문은 요청하지 않는다
    stale = {"url": "u", "title": "t", "posted": "2020-01-01", "pinned": True, "candidate": None, "evidence": ""}
    assert crawl_board.crawl(make_fetch([]), TODAY, [stale], no_sleep)[-1]["url"] != "u"


def test_candidate_equal_to_posted_date_is_dropped(monkeypatch):
    listing = crawl_board.parse_list(LIST_HTML)
    same_day = listing[1].posted
    monkeypatch.setattr(crawl_board, "extract_deadline", lambda line, ref: same_day)
    items = crawl_board.crawl(make_fetch([]), TODAY, [], no_sleep)
    dropped = next(i for i in items if i["posted"] == same_day.isoformat())
    assert dropped["candidate"] is None and dropped["evidence"] == ""


def test_second_page_failure_is_not_fatal():
    page2 = f"{crawl_board.LIST_URL}&page=2"
    items = crawl_board.crawl(make_fetch([], {page2}), TODAY, [], no_sleep)
    assert len(items) == 2
