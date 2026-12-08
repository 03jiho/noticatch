import assert from "node:assert/strict";
import test from "node:test";

import { bucketOf, buildRuler, dayDiff, ddayLabel, groupNotices, relativeTime } from "../board-lib.js";

const TODAY = "2026-12-08";
const n = (candidate, posted = "2026-12-01") => ({ candidate, posted, title: candidate ?? "없음" });

test("dayDiff: 월말과 연말을 넘어도 일수가 맞다", () => {
  assert.equal(dayDiff("2026-12-08", TODAY), 0);
  assert.equal(dayDiff("2027-01-08", TODAY), 31);
  assert.equal(dayDiff("2026-12-07", TODAY), -1);
  assert.equal(dayDiff(null, TODAY), null);
});

test("bucketOf 와 ddayLabel: 경계값", () => {
  const cases = [[null, "none"], [-1, "past"], [0, "soon"], [1, "soon"], [2, "week"], [7, "week"], [8, "later"]];
  for (const [diff, bucket] of cases) assert.equal(bucketOf(diff), bucket, String(diff));
  assert.equal(ddayLabel(0), "오늘");
  assert.equal(ddayLabel(3), "D-3");
  assert.equal(ddayLabel(-2), "2일 지남");
  assert.equal(ddayLabel(null), "후보 없음");
});

test("groupNotices: 묶음과 묶음 안 순서", () => {
  const g = groupNotices([n("2026-12-20"), n("2026-12-09"), n("2026-12-08"), n(null, "2026-12-05"), n(null, "2026-12-07"), n("2026-12-01"), n("2026-12-05"), n("2026-12-14")], TODAY);
  assert.deepEqual(g.soon.map((x) => x.candidate), ["2026-12-08", "2026-12-09"]);
  assert.deepEqual(g.week.map((x) => x.candidate), ["2026-12-14"]);
  assert.deepEqual(g.later.map((x) => x.candidate), ["2026-12-20"]);
  assert.deepEqual(g.none.map((x) => x.posted), ["2026-12-07", "2026-12-05"]);
  assert.deepEqual(g.past.map((x) => x.candidate), ["2026-12-05", "2026-12-01"]);
});

test("buildRuler: 14칸, 오늘부터, 요일과 건수, 눈금 밖 건수", () => {
  const { cells, later } = buildRuler(TODAY, [n("2026-12-08"), n("2026-12-08"), n("2026-12-21"), n("2026-12-22"), n("2027-01-04"), n(null), n("2026-12-01")]);
  assert.equal(cells.length, 14);
  assert.equal(cells[0].iso, "2026-12-08");
  assert.equal(cells[0].dow, 2); // 화요일
  assert.equal(cells[0].items.length, 2);
  assert.equal(cells[13].iso, "2026-12-21");
  assert.equal(cells[13].items.length, 1);
  assert.equal(cells[4].weekend, true); // 12-12 토요일
  assert.equal(later, 2); // 12-22, 2027-01-04
});

test("relativeTime", () => {
  const now = Date.parse("2026-12-08T12:00:00Z");
  assert.equal(relativeTime("2026-12-08T11:59:40Z", now), "방금 전");
  assert.equal(relativeTime("2026-12-08T11:15:00Z", now), "45분 전");
  assert.equal(relativeTime("2026-12-08T07:00:00Z", now), "5시간 전");
  assert.equal(relativeTime("2026-12-05T12:00:00Z", now), "3일 전");
  assert.equal(relativeTime("엉터리", now), "");
});
