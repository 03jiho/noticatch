// 공지 화면용 순수 함수 모음 (화면 없이 테스트할 수 있게 분리). 날짜는 "YYYY-MM-DD" 문자열로만 다룬다.

const MS_DAY = 86400000;

export const BUCKET_ORDER = ["soon", "week", "later", "none", "past"];
export const BUCKET_TITLES = {
  soon: "오늘과 내일",
  week: "이번 주",
  later: "그 이후",
  none: "마감일 후보가 없는 공지",
  past: "이미 지난 날짜",
};

export function parseIso(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return Date.UTC(y, m - 1, d);
}

export function toIso(ms) {
  return new Date(ms).toISOString().slice(0, 10);
}

/** 오늘로부터 며칠 뒤인가(지났으면 음수). 날짜가 없으면 null. */
export function dayDiff(iso, todayIso) {
  if (!iso) return null;
  return Math.round((parseIso(iso) - parseIso(todayIso)) / MS_DAY);
}

export function bucketOf(diff) {
  if (diff === null) return "none";
  if (diff < 0) return "past";
  if (diff <= 1) return "soon";
  if (diff <= 7) return "week";
  return "later";
}

export function ddayLabel(diff) {
  if (diff === null) return "후보 없음";
  if (diff === 0) return "오늘";
  return diff > 0 ? `D-${diff}` : `${-diff}일 지남`;
}

export function relativeTime(updatedIso, nowMs) {
  const t = Date.parse(updatedIso);
  if (Number.isNaN(t)) return "";
  const minutes = Math.floor((nowMs - t) / 60000);
  if (minutes < 1) return "방금 전";
  if (minutes < 60) return `${minutes}분 전`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}시간 전`;
  return `${Math.floor(hours / 24)}일 전`;
}

/** 공지를 마감까지 남은 정도로 묶는다. 묶음 안 순서: 가까운 마감 먼저(지난 것은 최근 것 먼저, 후보 없음은 올린 날 최신 먼저). */
export function groupNotices(notices, todayIso) {
  const groups = Object.fromEntries(BUCKET_ORDER.map((b) => [b, []]));
  for (const n of notices) groups[bucketOf(dayDiff(n.candidate, todayIso))].push(n);
  const byDate = (a, b) => a.candidate.localeCompare(b.candidate);
  for (const b of ["soon", "week", "later"]) groups[b].sort(byDate);
  groups.past.sort((a, b) => -byDate(a, b));
  groups.none.sort((a, b) => (b.posted || "").localeCompare(a.posted || ""));
  return groups;
}

/** 앞으로 `days`일의 눈금. 날마다 그날이 마감 후보인 공지와 요일을 담는다. later 는 눈금 밖(그 이후)의 건수. */
export function buildRuler(todayIso, notices, days = 14) {
  const start = parseIso(todayIso);
  const cells = [];
  for (let i = 0; i < days; i += 1) {
    const iso = toIso(start + i * MS_DAY);
    const dow = new Date(start + i * MS_DAY).getUTCDay();
    cells.push({
      iso,
      offset: i,
      dow,
      day: Number(iso.slice(8)),
      weekend: dow === 0 || dow === 6,
      items: notices.filter((n) => n.candidate === iso),
    });
  }
  const later = notices.filter((n) => dayDiff(n.candidate, todayIso) >= days).length;
  return { cells, later };
}
