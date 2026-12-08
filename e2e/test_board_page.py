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


def test_board_ruler_chips_and_groups(page, base_url):
    page.goto(f"{base_url}/board.html")
    expect(page.locator("#ruler .day")).to_have_count(14)
    expect(page.locator("#ruler .day.today")).to_have_count(1)
    # 공지는 마감까지 남은 정도로 묶여서 보인다
    assert page.locator("#results .group").count() >= 1
    assert page.locator("#results .group h3").first.inner_text().strip() != ""

    # 칩을 누르면 입력칸에 키워드가 들어가고 다시 누르면 빠진다
    chip = page.locator('.chip[data-kw="장학"]')
    chip.click()
    expect(page.locator("#include")).to_have_value("장학")
    expect(chip).to_have_attribute("aria-pressed", "true")
    chip.click()
    expect(page.locator("#include")).to_have_value("")

    # 눈금의 날짜를 누르면 그날 마감 후보만 보이고, 다시 누르면 풀린다
    enabled = page.locator("#ruler .day:not([disabled])")
    if enabled.count():
        total = page.locator("#results li").count()
        enabled.first.click()
        assert 0 < page.locator("#results li").count() <= total
        expect(enabled.first).to_have_attribute("aria-pressed", "true")
        enabled.first.click()
        assert page.locator("#results li").count() == total


def test_board_page_works_on_a_phone_without_horizontal_scroll(browser, base_url):
    ctx = browser.new_context(viewport={"width": 360, "height": 740})
    page = ctx.new_page()
    page.goto(f"{base_url}/board.html")
    expect(page.locator("#ruler .day")).to_have_count(14)
    overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 0
    ctx.close()
