"""체험 페이지(dashboard/demo.html)가 쓰는 샘플 데이터를 만든다.

experiments/cycle-1/corpus.json 의 공개 공지 발췌 19건에 대해, 실제 추출기(noticatch/deadlines.py)가 내놓는
마감일 "후보"를 계산해 dashboard/demo-data.json 으로 저장한다. 정답(expected)은 넣지 않는다.
브라우저에서는 추출을 다시 하지 않고 이 파일의 값을 보여 준다(추출기는 파이썬이다).

    python3 scripts/build_demo_data.py          # 파일을 갱신
    python3 scripts/build_demo_data.py --check  # 최신이 아니면 실패(1)
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from noticatch.deadlines import extract_deadline  # noqa: E402

CORPUS = ROOT / "experiments" / "cycle-1" / "corpus.json"
OUT = ROOT / "dashboard" / "demo-data.json"


def build() -> dict:
    cases = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]
    notices = []
    for c in cases:
        candidate = extract_deadline(c["snippet"], date.fromisoformat(c["ref_date"]))
        notices.append(
            {
                "id": c["id"],
                "source": c["source"],
                "text": c["snippet"],
                "candidate": candidate.isoformat() if candidate else None,
            }
        )
    return {
        "note": "공개된 학교 게시판 공지에서 마감일이 적힌 줄만 발췌한 샘플이다. candidate 는 추출기가 낸 후보이며 틀릴 수 있다.",
        "notices": notices,
    }


def render(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = render(build())
    if args.check:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
            print("demo-data.json 이 최신이 아닙니다. python3 scripts/build_demo_data.py 를 실행하세요.", file=sys.stderr)
            return 1
        print("demo-data.json 최신")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)} 갱신 ({len(json.loads(text)['notices'])}건)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
