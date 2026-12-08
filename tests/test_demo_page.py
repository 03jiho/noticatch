"""체험 페이지(dashboard/demo.html)의 데이터·링크·키워드 규칙 일관성 테스트."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DASH = ROOT / "dashboard"
sys.path.insert(0, str(ROOT / "scripts"))

import build_demo_data  # noqa: E402
import build_pages_site  # noqa: E402


def test_demo_data_is_up_to_date_and_has_no_answers():
    expected = build_demo_data.render(build_demo_data.build())
    assert (DASH / "demo-data.json").read_text(encoding="utf-8") == expected
    raw = (DASH / "demo-data.json").read_text(encoding="utf-8")
    assert '"expected"' not in raw  # 정답을 화면 데이터에 싣지 않는다


def test_demo_data_comes_from_the_real_extractor():
    data = json.loads((DASH / "demo-data.json").read_text(encoding="utf-8"))["notices"]
    corpus = json.loads((ROOT / "experiments" / "cycle-1" / "corpus.json").read_text(encoding="utf-8"))["cases"]
    assert [n["id"] for n in data] == [c["id"] for c in corpus]
    by_id = {n["id"]: n for n in data}
    assert by_id["c01"]["candidate"] == "2026-03-11"


def test_page_states_it_is_a_sample_and_a_candidate():
    html = (DASH / "demo.html").read_text(encoding="utf-8")
    for needed in ("체험판입니다", "개발 중인 학생 프로젝트", "샘플", "후보", "원문"):
        assert needed in html
    assert "개인정보를 수집하지 않습니다" in html


def test_page_uses_only_relative_links_so_pr_previews_work():
    # PR 프리뷰는 하위 경로에서 서비스되므로 '/' 로 시작하는 링크는 깨진다
    assert build_pages_site.check_relative_links((DASH / "demo.html").read_text(encoding="utf-8")) == []
    for js in ("demo.js", "demo-lib.js"):
        text = (DASH / js).read_text(encoding="utf-8")
        assert not re.search(r"""fetch\(["']/""", text)


def test_keywords_module_is_a_verbatim_copy_of_the_package():
    # 페이지가 쓰는 규칙이 서버/패키지의 규칙과 어긋나지 않게 한다
    assert (DASH / "noticatch-keywords.js").read_text(encoding="utf-8") == (
        ROOT / "packages" / "noticatch-keywords" / "src" / "index.js"
    ).read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("node") is None, reason="node 가 필요하다")
def test_node_unit_tests_for_ics_library():
    out = subprocess.run(["node", "--test", str(DASH / "test" / "demo-lib.test.mjs")], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stdout + out.stderr


def test_board_page_disclaims_candidates_and_uses_relative_paths():
    html = (DASH / "board.html").read_text(encoding="utf-8")
    for needed in ("개발 중인 학생 프로젝트", "후보", "틀릴 수 있습니다", "원문"):
        assert needed in html
    assert build_pages_site.check_relative_links(html) == []
    js = (DASH / "board.js").read_text(encoding="utf-8")
    assert 'fetch("board-data.json")' in js


def test_board_data_has_only_the_fields_the_page_needs():
    data = json.loads((DASH / "board-data.json").read_text(encoding="utf-8"))
    assert {"updated", "source", "items"} <= data.keys()
    for item in data["items"]:
        assert set(item) == {"url", "title", "posted", "pinned", "candidate", "evidence"}
        assert len(item["evidence"]) <= 120  # 원문 전체를 싣지 않는다


def test_board_assets_exist_and_are_wired_with_relative_paths():
    html = (DASH / "board.html").read_text(encoding="utf-8")
    assert 'href="board.css"' in html and 'src="board.js"' in html
    for name in ("board.css", "board-lib.js"):
        assert (DASH / name).is_file()
    js = (DASH / "board.js").read_text(encoding="utf-8")
    assert 'from "./board-lib.js"' in js and "textContent" in js
    assert "innerHTML" not in js  # 공지 제목은 학교 사이트의 글이라 HTML로 넣지 않는다
    css = (DASH / "board.css").read_text(encoding="utf-8")
    assert "prefers-color-scheme: dark" in css and "prefers-reduced-motion" in css
    assert "url(/" not in css  # PR 프리뷰는 하위 경로에서 서비스된다


@pytest.mark.skipif(shutil.which("node") is None, reason="node 가 필요하다")
def test_node_unit_tests_for_board_lib():
    out = subprocess.run(["node", "--test", str(DASH / "test" / "board-lib.test.mjs")], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stdout + out.stderr
