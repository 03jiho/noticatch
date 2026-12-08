"""학과 공지 게시판을 읽어 dashboard/board-data.json 을 갱신한다.

허락 범위와 수집 원칙은 docs/board-access.md 에 있다. 요약:
- 공개 목록과 본문만 읽고, 새 글만 가져온다(이미 있는 글은 다시 요청하지 않는다).
- 요청 사이에 간격을 두고, 한 번에 가져오는 새 글 수에 상한을 둔다.
- data/CRAWL_DISABLED 파일이 있으면 아무것도 요청하지 않고 끝낸다(중단 요청이 왔을 때 쓰는 스위치).
- 원문 전체는 저장하지 않는다. 제목, 날짜, 링크, 마감일 후보, 후보가 나온 한 줄만 남긴다.

종료 코드: 0 정상(또는 중단 스위치), 2 목록을 가져오지 못함(접속 문제일 수 있어 워크플로를 실패시킨다).
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.error import URLError

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from noticatch.board import BOARD_URL, parse_list, parse_view_body  # noqa: E402
from noticatch.deadlines import extract_deadline  # noqa: E402

LIST_URL = f"{BOARD_URL}?mCode=MN044"
OUT = ROOT / "dashboard" / "board-data.json"
DISABLE_FLAG = ROOT / "data" / "CRAWL_DISABLED"
USER_AGENT = "NotiCatchBot/0.1 (+https://github.com/03jiho/noticatch; student project)"
MAX_NEW = 20  # 한 번에 새로 가져올 글 수 상한
PAGES = 2  # 1페이지는 고정글만 있고 일반 공지는 2페이지부터 시작한다
KEEP = 200  # 저장해 둘 글 수 상한
MAX_AGE_DAYS = 90  # 이보다 오래된 글은 가져오지도 저장하지도 않는다(고정된 옛 공지 제외)
DELAY_SECONDS = 3.0
ATTEMPTS = 2

Fetch = Callable[[str], str]


class FetchError(Exception):
    pass


def http_fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 (고정된 https 주소만 쓴다)
            return response.read().decode("utf-8", errors="replace")
    except (URLError, TimeoutError, OSError) as exc:
        raise FetchError(f"{url}: {exc}") from exc


def fetch_with_retry(fetch: Fetch, url: str, sleep: Callable[[float], None]) -> str:
    last: FetchError | None = None
    for attempt in range(ATTEMPTS):
        try:
            return fetch(url)
        except FetchError as exc:
            last = exc
            if attempt + 1 < ATTEMPTS:
                sleep(DELAY_SECONDS * 2)
    assert last is not None
    raise last


def find_candidate(title: str, body: str, ref: date) -> tuple[date | None, str]:
    """제목과 본문 줄을 차례로 보며 마감일 후보와 그 줄을 찾는다."""
    for line in [title, *body.splitlines()]:
        found = extract_deadline(line, ref)
        if found is not None:
            return found, line[:120]
    return None, ""


def is_recent(posted: date | None, today: date) -> bool:
    return posted is None or posted >= today - timedelta(days=MAX_AGE_DAYS)


def crawl(fetch: Fetch, today: date, known: list[dict], sleep: Callable[[float], None] = time.sleep) -> list[dict]:
    """새 글만 본문까지 읽어 known 에 합친 목록을 돌려준다. 목록을 못 받으면 FetchError."""
    listing = parse_list(fetch_with_retry(fetch, LIST_URL, sleep))  # 1페이지는 실패하면 중단
    for page in range(2, PAGES + 1):
        sleep(DELAY_SECONDS)
        try:
            listing += parse_list(fetch_with_retry(fetch, f"{LIST_URL}&page={page}", sleep))
        except FetchError as exc:
            print(f"{page}페이지를 건너뜀: {exc}", file=sys.stderr)
    listing = list({item.url: item for item in listing}.values())  # 페이지 사이 중복 제거
    seen = {item["url"] for item in known}
    recent = [item for item in listing if is_recent(item.posted, today)]
    recent.sort(key=lambda item: item.posted or today, reverse=True)  # 고정글이 앞에 와도 최신 글부터
    fresh = [item for item in recent if item.url not in seen][:MAX_NEW]
    merged = [it for it in known if is_recent(date.fromisoformat(it["posted"]) if it["posted"] else None, today)]
    for item in fresh:
        sleep(DELAY_SECONDS)
        try:
            body = parse_view_body(fetch_with_retry(fetch, item.url, sleep))
        except FetchError as exc:
            print(f"건너뜀(다음 실행에서 다시 시도): {exc}", file=sys.stderr)
            continue
        candidate, evidence = find_candidate(item.title, body, item.posted or today)
        if candidate is not None and candidate == item.posted:
            candidate, evidence = None, ""  # 글 올린 날과 같은 날짜는 마감이 아니라 작성일일 가능성이 높다
        merged.append(
            {
                "url": item.url,
                "title": item.title,
                "posted": item.posted.isoformat() if item.posted else None,
                "pinned": item.pinned,
                "candidate": candidate.isoformat() if candidate else None,
                "evidence": evidence,
            }
        )
    merged.sort(key=lambda it: (it["posted"] or "", it["url"]), reverse=True)
    return merged[:KEEP]


def render(items: list[dict], now: datetime) -> str:
    doc = {"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "source": LIST_URL, "items": items}
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def load_known(path: Path = OUT) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("items", [])


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    if DISABLE_FLAG.exists():
        print("data/CRAWL_DISABLED 가 있어 수집하지 않는다.")
        return 0
    known = load_known()
    now = datetime.now(UTC)
    try:
        items = crawl(http_fetch, now.date(), known)
    except FetchError as exc:
        print(f"목록을 가져오지 못했다: {exc}", file=sys.stderr)
        return 2
    OUT.parent.mkdir(exist_ok=True)
    if [i for i in items] != known:  # 바뀐 게 있을 때만 쓴다(갱신 시각만 바뀌는 커밋을 막는다)
        OUT.write_text(render(items, now), encoding="utf-8")
    print(f"저장된 글 {len(items)}건 (새로 추가 {len(items) - len(known)}건)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
