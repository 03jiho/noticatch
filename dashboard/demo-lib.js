// 체험 페이지용 순수 함수 모음 (화면 없이 테스트할 수 있게 분리). .ics 는 RFC 5545 를 따른다.
// 파이썬 쪽 noticatch/ics.py 와 같은 규칙: 종일 일정, 75옥텟 접기, CRLF.

const CRLF = "\r\n";
const MAX_OCTETS = 75;
const encoder = new TextEncoder();

export function escapeText(text) {
  return String(text)
    .replace(/\\/g, "\\\\")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/\r?\n/g, "\\n");
}

/** 한 줄이 75옥텟(UTF-8 바이트)을 넘으면 접는다. 접은 줄은 공백 하나로 시작한다. 글자 한가운데서 자르지 않는다. */
export function foldLine(line) {
  if (encoder.encode(line).length <= MAX_OCTETS) return line;
  const parts = [];
  let current = "";
  let bytes = 0;
  let limit = MAX_OCTETS;
  for (const ch of line) {
    const size = encoder.encode(ch).length;
    if (bytes + size > limit) {
      parts.push(current);
      current = "";
      bytes = 1; // 이어지는 줄 맨 앞 공백
      limit = MAX_OCTETS;
    }
    current += ch;
    bytes += size;
  }
  parts.push(current);
  return parts.map((p, i) => (i === 0 ? p : " " + p)).join(CRLF);
}

function compact(isoDate) {
  return isoDate.replaceAll("-", "");
}

function nextDay(isoDate) {
  const [y, m, d] = isoDate.split("-").map(Number);
  const next = new Date(Date.UTC(y, m - 1, d + 1));
  return next.toISOString().slice(0, 10);
}

function stamp(now) {
  return now.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
}

function uid(source, id) {
  return `demo-${id}-${source.replace(/[^a-z0-9]/gi, "").slice(-12)}@noticatch`;
}

/** 마감일 후보가 있는 공지만 일정으로 만든다. 일정 제목에 "확인 필요"를 붙여 후보임을 잊지 않게 한다. */
export function buildIcs(notices, now = new Date(), name = "NotiCatch 체험 (샘플)") {
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//NotiCatch//Demo//KO", `X-WR-CALNAME:${escapeText(name)}`];
  for (const n of notices) {
    if (!n.candidate) continue;
    const summary = `[확인 필요] ${n.text.length > 40 ? n.text.slice(0, 40) + "…" : n.text}`;
    lines.push(
      "BEGIN:VEVENT",
      `UID:${uid(n.source, n.id)}`,
      `DTSTAMP:${stamp(now)}`,
      `DTSTART;VALUE=DATE:${compact(n.candidate)}`,
      `DTEND;VALUE=DATE:${compact(nextDay(n.candidate))}`,
      `SUMMARY:${escapeText(summary)}`,
      `DESCRIPTION:${escapeText(`추출한 후보 마감일입니다. 틀릴 수 있으니 원문을 확인하세요.\n원문 줄: ${n.evidence || n.text}`)}`,
      `URL:${n.source}`,
      "END:VEVENT",
    );
  }
  lines.push("END:VCALENDAR");
  return lines.map((l) => foldLine(l) + CRLF).join("");
}

/** "1~3개를 쉼표로" 입력을 키워드 배열로. 빈 칸은 버리고 최대 3개만 쓴다. */
export function parseKeywords(raw, max = 3) {
  return String(raw ?? "")
    .split(/[,，\n]/)
    .map((s) => s.trim())
    .filter(Boolean)
    .slice(0, max);
}
