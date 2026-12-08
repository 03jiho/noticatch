"""E2E: 수집한 실제 공지 화면. 데이터는 저장소의 dashboard/board-data.json 이라 개수는 고정하지 않는다."""
from playwright.sync_api import expect


def test_board_page_shows_disclaimer_filters_and_downloads(page, base_url, tmp_path):
    page.goto(f"{base_url}/board.html")
    expect(page.locator("#notice")).to_contain_text("개발 중인 학생 프로젝트")
    expect(page.locator("#notice")).to_contain_text("틀릴 수 있습니다")
    expect(page.locator("#results li").first).to_be_visible()
    total = page.locator("#results li").count()
    assert total > 0
    # 모든 카드에 원문 링크가 있고 새 탭으로 안전하게 열린다
    link = page.locator("#results li a").first
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    assert "computer.donga.ac.kr" in (link.get_attribute("href") or "")

    page.fill("#include", "존재하지않는키워드")
    expect(page.locator("#results li")).to_have_count(0)
    expect(page.locator("#download")).to_be_disabled()

    page.fill("#include", "")
    if page.locator("#download").is_enabled():  # 앞으로 올 후보가 있을 때만 받을 수 있다
        with page.expect_download() as info:
            page.click("#download")
        path = tmp_path / "board.ics"
        info.value.save_as(path)
        text = path.read_text(encoding="utf-8")
        assert text.startswith("BEGIN:VCALENDAR") and "[확인 필요]" in text
