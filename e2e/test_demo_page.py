"""E2E: 체험 페이지에서 키워드로 걸러 보고, 후보 표시를 확인하고, .ics 를 내려받는다."""
from playwright.sync_api import expect


def test_demo_filter_candidate_and_download(page, base_url, tmp_path):
    page.goto(f"{base_url}/demo.html")
    # 샘플임을 알리는 안내가 처음부터 보인다
    expect(page.locator("#notice")).to_contain_text("체험판입니다")
    expect(page.locator("#notice")).to_contain_text("후보")
    # 키워드가 없으면 샘플 전체(19건)가 보이고 마감일 후보에는 항상 '확인 필요'가 붙는다
    expect(page.locator("#results li")).to_have_count(19)
    candidates = page.locator("#results .cand .badge")
    assert candidates.count() == 18
    expect(candidates.first).to_have_text("후보 · 확인 필요")

    # 키워드로 거르기: 포함은 OR, 제외가 우선
    page.fill("#include", "장학")
    count = page.locator("#results li").count()
    assert 0 < count < 19
    page.fill("#exclude", "교외")
    assert page.locator("#results li").count() < count

    # 아무것도 안 맞으면 다운로드 버튼이 꺼진다
    page.fill("#include", "존재하지않는키워드")
    expect(page.locator("#results li")).to_have_count(0)
    expect(page.locator("#download")).to_be_disabled()

    # .ics 내려받기: 일정마다 [확인 필요] 가 붙는다
    page.fill("#include", "")
    page.fill("#exclude", "")
    with page.expect_download() as info:
        page.click("#download")
    path = tmp_path / "demo.ics"
    info.value.save_as(path)
    text = path.read_text(encoding="utf-8")
    assert text.startswith("BEGIN:VCALENDAR") and text.rstrip().endswith("END:VCALENDAR")
    assert text.count("BEGIN:VEVENT") == 18
    assert text.count("[확인 필요]") >= 18
