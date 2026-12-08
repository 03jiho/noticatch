import json
from datetime import date
from pathlib import Path

import pytest

from noticatch.deadlines import extract_deadline
from noticatch.deadlines_v2 import extract_deadline_v2

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 8)


def iso(d):
    return d.isoformat() if d else None


def test_deadline_label_beats_event_date():
    body = "시험일자 2026. 12. 11.(금) 14:00 접수일정 : 2026. 12. 02.(수) ~ 12. 09.(수) 17시까지"
    assert extract_deadline_v2("모의토익", body, date(2026, 11, 26))[0] == date(2026, 12, 9)


def test_event_date_only_gives_no_candidate():
    got = extract_deadline_v2("워크숍", "일 시: 2026. 12. 4.(금) 10:00 ~ 16:30 신청방법: 네이버 폼", TODAY)
    assert got == (None, "")


def test_range_uses_its_end_and_ignores_unlabeled_start():
    assert extract_deadline_v2("진단", "진단 기간 : 2026. 11. 3. (화) ~ 2027. 1. 15. (금)", TODAY)[0] == date(2027, 1, 15)


def test_recognition_period_is_not_the_application_period():
    body = "인정기간 : 2026.01.01.(수)~ 2026.12.31.(목)신청기간 : 2026.12.21.(월) ~ 2027.01.08.(수) 12:00"
    assert extract_deadline_v2("장학", body, TODAY)[0] == date(2027, 1, 8)


def test_label_after_date_counts():
    got = extract_deadline_v2("제출", "작성하여 (2026.11.27.(금) 14:00까지 꼭 제출해 주세요.)", date(2026, 11, 23))
    assert got[0] == date(2026, 11, 27)


def test_slash_date_and_tilde_month_day():
    assert extract_deadline_v2("채용마감일 2026/07/03 17:00", "", date(2026, 6, 20))[0] == date(2026, 7, 3)
    assert extract_deadline_v2("신청기간 : 2026. 6. 15. 10시 ~ 7. 3. 17시", "", date(2026, 6, 10))[0] == date(2026, 7, 3)


def test_no_date_or_empty_body():
    assert extract_deadline_v2("안내", "날짜 없는 글", TODAY) == (None, "")
    assert extract_deadline_v2("", "", TODAY) == (None, "")


def test_evidence_is_short_and_readable():
    _, evidence = extract_deadline_v2("제출", "서류는 신청기간 : 2026.12.21.(월) ~ 2027.01.08.(수) 12:00 까지 내세요", TODAY)
    assert 0 < len(evidence) <= 120 and "2027.01.08" in evidence


def test_cycle2_dev_cases_regression():
    # 오류 분석용 15건: 이 자료를 보고 규칙을 만들었으므로 판정이 아니라 회귀 테스트다.
    doc = json.loads((ROOT / "experiments" / "cycle-2" / "dev_cases.json").read_text(encoding="utf-8"))
    wrong = []
    for c in doc["cases"]:
        got, _ = extract_deadline_v2(c["title"], c["body"], date.fromisoformat(c["ref_date"]))
        if iso(got) != c["expected"]:
            wrong.append((c["id"], c["expected"], iso(got)))
    assert wrong == []


def test_not_worse_than_v1_on_cycle1_snippets():
    corpus = json.loads((ROOT / "experiments" / "cycle-1" / "corpus.json").read_text(encoding="utf-8"))["cases"]
    v1 = v2 = 0
    for c in corpus:
        ref = date.fromisoformat(c["ref_date"])
        v1 += iso(extract_deadline(c["snippet"], ref)) == c["expected"]
        v2 += iso(extract_deadline_v2(c["snippet"], "", ref)[0]) == c["expected"]
    assert v1 == 16  # Cycle 1 결과(16/19)가 그대로 재현된다
    assert v2 >= v1


@pytest.mark.parametrize("title,body", [("a", "b" * 5000), ("", "~" * 50)])
def test_odd_inputs_do_not_crash(title, body):
    extract_deadline_v2(title, body, TODAY)


def test_label_on_previous_line_is_used():
    # 실제 게시판 본문은 라벨과 날짜가 줄바꿈으로 나뉘어 있다.
    body = "반드시 아래 시간에 반납하시기 바랍니다.\n\n<반납 일시>\n12월 16일(수)\n14:00~15:00\n\n*시험날 미리 챙겨 오세요."
    assert extract_deadline_v2("교재 반납 안내", body, TODAY)[0] == date(2026, 12, 16)


def test_previous_line_label_does_not_override_own_line_label():
    body = "신청기간 안내\n시험일 : 2026. 12. 11.(금)"
    assert extract_deadline_v2("안내", body, TODAY) == (None, "")
