"""공지 한 편(제목과 본문)에서 마감일 후보를 고른다. 2판.

1판(`deadlines.py`)은 한 줄에서 날짜를 뽑는다. 본문 전체에 쓰면 날짜가 있는 첫 줄에서 멈춰서
행사일, 시험일, 인정기간을 마감으로 읽는다. 2판은 날짜마다 바로 앞뒤 글자(라벨)를 보고 점수를 매긴다.

- 날짜 앞의 가장 가까운 라벨이 접수, 신청, 제출, 반납, 마감 같은 말이면 +4, 시험, 행사, 발표 같은 말이면 -4.
- `A ~ B` 의 B 이거나 `~ B` 이면 +2, 뒤에 `까지`, `마감`이 붙으면 +2, 뒤에 제출, 접수 같은 말이 붙으면 +2.
- 점수가 2 이상인 것만 후보로 하고, 가장 높은 것을 고른다(같으면 먼저 나온 것). 없으면 None, 추측하지 않는다.

한계: 이 규칙은 실제 학과 공지 15건과 Cycle 1에서 틀린 유형을 보고 만들었다. 그 자료로 낸 점수는 판정이 아니다.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from noticatch.deadlines import _PATTERNS, _YEAR_BEFORE, _build, _fill_year

MIN_SCORE = 2
_COMPOUND = re.compile(r"(접수|신청|제출|반납|마감|등록|응모|지원)\s*(가능\s*)?(일시|일자|기간|일정|기한)?")
_STRONG = "§"  # 접수, 신청 같은 라벨을 한 글자로 바꿔 둔 표시
_NEG = re.compile(
    r"시험|행사|개최|발표|결과|시상|심사|인정|성적|일\s*시|일\s*자|수업|교육|운영|개강|입실|답변|회신|출입|워크숍|강연|설명회"
)
_AFTER_STRONG = re.compile(r"제출|접수|신청|마감")
_UNTIL = re.compile(r"까지|마감")
# 1판에 없는 표기: 2026/07/03, 그리고 `~ 7. 3. 17시` 처럼 ~ 바로 뒤의 요일 없는 월.일.
_EXTRA: tuple[tuple[re.Pattern[str], bool], ...] = (
    (re.compile(r"(?<![\d/])(\d{4})/(\d{1,2})/(\d{1,2})(?!\d)"), True),
    (re.compile(r"(?<=~)\s*(\d{1,2})\.\s*(\d{1,2})\.(?=\s|$)"), False),
)
_WINDOW_BEFORE = 24
_WINDOW_AFTER = 14


@dataclass(frozen=True)
class _Mention:
    start: int
    end: int
    day: date


def _mentions(text: str, today: date) -> list[_Mention]:
    found: list[_Mention] = []
    for pattern, has_year in (*_PATTERNS, *_EXTRA):
        for m in pattern.finditer(text):
            if has_year:
                parsed = _build(*(int(g) for g in m.groups()))
            elif _YEAR_BEFORE.search(text[max(0, m.start() - 8) : m.start()]):
                continue
            else:
                parsed = _fill_year(int(m.group(1)), int(m.group(2)), today)
            if parsed is not None:
                found.append(_Mention(m.start(), m.end(), parsed))
    unique = {(x.start, x.day): x for x in found}  # 같은 자리를 두 패턴이 잡으면 하나만
    return sorted(unique.values(), key=lambda x: x.start)


def _has_label(piece: str) -> bool:
    return bool(_COMPOUND.search(piece) or _NEG.search(piece))


def _label_kind(before: str) -> str:
    """날짜 앞 글자에서 가장 가까운 라벨이 마감 쪽(strong), 마감이 아닌 쪽(neg), 없음(none) 중 무엇인가."""
    # 라벨이 앞 줄에 따로 있는 글(`<반납 일시>` 줄바꿈 `12월 16일`)이 있어서, 이 줄에 라벨이 없으면 앞 줄도 본다.
    pieces = before.split("\n")
    here = pieces[-1]
    if not _has_label(here) and len(pieces) > 1:
        here = pieces[-2] + " " + here
    marked = _COMPOUND.sub(_STRONG, here)
    last_strong = marked.rfind(_STRONG)
    last_neg = -1
    for m in _NEG.finditer(marked):
        last_neg = m.start()
    if last_strong < 0 and last_neg < 0:
        return "none"
    return "strong" if last_strong > last_neg else "neg"


def _score(text: str, before_pos: int, end: int, is_range_end: bool) -> int:
    before = text[max(0, before_pos - _WINDOW_BEFORE) : before_pos]
    kind = _label_kind(before)
    score = {"strong": 4, "neg": -4, "none": 0}[kind]
    after = text[end : end + _WINDOW_AFTER].split("\n", 1)[0]
    if is_range_end:
        score += 2
    if _UNTIL.search(after):
        score += 2
    if kind != "neg" and _AFTER_STRONG.search(text[end : end + 22].split("\n", 1)[0]):
        score += 2
    return score


def extract_deadline_v2(title: str, body: str, today: date) -> tuple[date | None, str]:
    """(마감일 후보, 근거가 된 글 한 토막). 후보가 없으면 (None, "")."""
    text = f"{title}\n{body}"
    mentions = _mentions(text, today)
    best: tuple[int, int, date, int, int] | None = None  # (score, -pos, day, start, end)
    i = 0
    while i < len(mentions):
        cur = mentions[i]
        nxt = mentions[i + 1] if i + 1 < len(mentions) else None
        # `A ~ B`: 두 날짜 사이에 ~ 가 있으면 범위. 라벨은 A 앞에서 본다.
        if nxt and "~" in text[cur.end : nxt.start] and nxt.start - cur.end <= 24:
            label_pos, end_m, is_end = cur.start, nxt, True
            step = 2
        else:
            before_text = text[max(0, cur.start - 4) : cur.start]
            is_end = "~" in before_text  # `~ B`
            label_pos = text.rfind("~", 0, cur.start) if is_end else cur.start
            end_m, step = cur, 1
        score = _score(text, label_pos, end_m.end, is_end)
        if score >= MIN_SCORE:
            cand = (score, -end_m.start, end_m.day, max(0, label_pos - 18), end_m.end + 16)
            if best is None or cand[:2] > best[:2]:
                best = cand
        i += step
    if best is None:
        return None, ""
    return best[2], _snippet(text, best[3], best[4])


def _snippet(text: str, start: int, end: int) -> str:
    """근거 토막: 단어 중간에서 시작하거나 끝나지 않게 공백 경계로 다듬는다."""
    end = min(end, len(text))
    if start > 0 and not text[start - 1].isspace():
        gap = re.search(r"\s", text[start:end])
        start = start + gap.end() if gap else start
    if end < len(text) and not text[end].isspace():
        cut = text.rfind(" ", start, end)
        end = cut if cut > start else end
    return " ".join(text[start:end].split())[:120]
