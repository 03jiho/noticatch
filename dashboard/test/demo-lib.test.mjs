import assert from "node:assert/strict";
import test from "node:test";

import { buildIcs, escapeText, foldLine, parseKeywords } from "../demo-lib.js";

const notice = (over = {}) => ({ id: "c01", source: "https://example.org/n/1", text: "[장학] 신청 (~3.11(수) 12시까지)", candidate: "2026-03-11", ...over });

test("escapeText 는 쉼표·세미콜론·역슬래시·줄바꿈을 이스케이프한다", () => {
  assert.equal(escapeText("a,b;c\\d\ne"), "a\\,b\\;c\\\\d\\ne");
});

test("foldLine 은 75옥텟 이하로 접고, 한글 한가운데서 자르지 않는다", () => {
  const long = "SUMMARY:" + "가".repeat(60);
  const folded = foldLine(long);
  const lines = folded.split("\r\n");
  assert.ok(lines.length > 1);
  for (const l of lines) assert.ok(new TextEncoder().encode(l).length <= 75, l);
  assert.ok(lines.slice(1).every((l) => l.startsWith(" ")));
  assert.equal(lines.map((l, i) => (i ? l.slice(1) : l)).join(""), long); // 이어 붙이면 원문
});

test("buildIcs: 후보가 있는 공지만 종일 일정이 되고 제목에 [확인 필요] 가 붙는다", () => {
  const ics = buildIcs([notice(), notice({ id: "c02", candidate: null })], new Date("2026-12-08T00:00:00Z"));
  assert.equal(ics.split("BEGIN:VEVENT").length - 1, 1);
  assert.match(ics, /DTSTART;VALUE=DATE:20260311\r\n/);
  assert.match(ics, /DTEND;VALUE=DATE:20260312\r\n/);
  assert.match(ics, /SUMMARY:\[확인 필요\]/);
  assert.match(ics, /DTSTAMP:20261208T000000Z\r\n/);
  assert.ok(ics.endsWith("END:VCALENDAR\r\n"));
});

test("buildIcs: 월말·연말 다음 날을 올바르게 계산한다", () => {
  const ics = buildIcs([notice({ candidate: "2026-12-31" })]);
  assert.match(ics, /DTEND;VALUE=DATE:20270101\r\n/);
});

test("parseKeywords: 빈 칸 제거, 최대 3개", () => {
  assert.deepEqual(parseKeywords(" 장학, ,인턴,교환 , 기타"), ["장학", "인턴", "교환"]);
  assert.deepEqual(parseKeywords(""), []);
});

test("buildIcs: 근거 줄(evidence)이 있으면 설명에 그 줄을 쓰고, 세미콜론도 이스케이프한다", () => {
  const ics = buildIcs([notice({ evidence: "접수기간 ~2026.12.16.(수); 23:59까지" })]).replaceAll("\r\n ", "");
  assert.ok(ics.includes("원문 줄: 접수기간 ~2026.12.16.(수)\\; 23:59까지"), ics);
});
