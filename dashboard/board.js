import { filterNotices } from "./noticatch-keywords.js";
import { buildIcs, parseKeywords } from "./demo-lib.js";
import { BUCKET_ORDER, BUCKET_TITLES, bucketOf, buildRuler, dayDiff, ddayLabel, groupNotices, relativeTime } from "./board-lib.js";

const $ = (id) => document.getElementById(id);
const CHIPS = ["장학", "공모전", "자격", "토익", "강의평가"];
const DOW = ["일", "월", "화", "수", "목", "금", "토"];
let notices = [];
let selectedDay = null;

function todayIso() {
  const t = new Date();
  return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
}

function seq(url) {
  const m = /board_seq=(\d+)/.exec(url);
  return m ? m[1] : url.slice(-12);
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function currentRule() {
  return { include: parseKeywords($("include").value), exclude: parseKeywords($("exclude").value, 10) };
}

function keywordMatches() {
  return filterNotices(notices, currentRule());
}

function renderRuler(matches, today) {
  const { cells, later } = buildRuler(today, matches);
  const ruler = $("ruler");
  ruler.replaceChildren();
  let order = 0;
  for (const c of cells) {
    const btn = el("button", `day${c.weekend ? " weekend" : ""}${c.offset === 0 ? " today" : ""}`);
    btn.type = "button";
    btn.disabled = c.items.length === 0;
    btn.dataset.iso = c.iso;
    btn.setAttribute("aria-pressed", String(selectedDay === c.iso));
    const month = Number(c.iso.slice(5, 7));
    btn.setAttribute("aria-label", `${month}월 ${c.day}일 ${DOW[c.dow]}요일${c.offset === 0 ? " 오늘" : ""}, 마감 후보 ${c.items.length}건`);
    btn.append(el("span", "dow", DOW[c.dow]), el("span", "num", String(c.day)));
    const dots = el("span", "dots");
    dots.setAttribute("aria-hidden", "true");
    for (const _ of c.items.slice(0, 3)) {
      const dot = el("span", "dot");
      dot.dataset.b = bucketOf(c.offset);
      dot.style.setProperty("--i", String(order++));
      dots.append(dot);
    }
    btn.append(dots);
    btn.addEventListener("click", () => {
      selectedDay = selectedDay === c.iso ? null : c.iso;
      render();
    });
    ruler.append(btn);
  }
  const none = matches.filter((n) => !n.candidate).length;
  const parts = [];
  if (later) parts.push(`14일 뒤 이후 마감 후보 ${later}건`);
  if (none) parts.push(`마감일 후보가 없는 공지 ${none}건`);
  $("ruler-note").textContent = parts.length ? `눈금 밖에 ${parts.join(", ")}이 있어요.` : "눈금 밖에 남은 공지는 없어요.";
}

function renderRow(n, bucket, today) {
  const diff = dayDiff(n.candidate, today);
  const li = el("li", "row");
  const tile = el("div", "tile");
  if (n.candidate) {
    tile.append(el("span", "mon", `${Number(n.candidate.slice(5, 7))}월`), el("span", "d", String(Number(n.candidate.slice(8)))), el("span", "dd", ddayLabel(diff)));
  } else {
    tile.append(el("span", "d", "?"), el("span", "dd", ddayLabel(null)));
  }
  const body = el("div");
  body.append(el("p", "title", n.title));
  if (n.candidate && n.evidence && n.evidence !== n.title) body.append(el("p", "ev", `근거: ${n.evidence}`));
  const meta = el("p", "meta");
  if (n.candidate) meta.append(el("span", "badge", "후보, 확인 필요"));
  meta.append(el("span", "", `올린 날 ${n.posted ?? "알 수 없음"}`));
  body.append(meta);
  const link = el("a", "src", "원문 보기");
  link.href = n.url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  li.append(tile, body, link);
  return li;
}

function renderGroups(shown, today) {
  const root = $("results");
  root.replaceChildren();
  if (shown.length === 0) {
    const empty = el("div", "", "조건에 맞는 공지가 없어요. 키워드를 줄이거나 지워 보세요.");
    empty.id = "empty";
    root.append(empty);
    return;
  }
  const groups = groupNotices(shown, today);
  for (const b of BUCKET_ORDER) {
    if (groups[b].length === 0) continue;
    const section = el("section", "group");
    section.dataset.b = b;
    const h = el("h3", "", BUCKET_TITLES[b]);
    h.append(el("span", "n", `${groups[b].length}건`));
    const ul = el("ul");
    for (const n of groups[b]) ul.append(renderRow(n, b, today));
    section.append(h, ul);
    root.append(section);
  }
}

function render() {
  const today = todayIso();
  const matches = keywordMatches();
  renderRuler(matches, today);
  const shown = selectedDay ? matches.filter((n) => n.candidate === selectedDay) : matches;
  renderGroups(shown, today);
  const upcoming = shown.filter((n) => dayDiff(n.candidate, today) >= 0);
  const dayText = selectedDay ? ` (${Number(selectedDay.slice(5, 7))}월 ${Number(selectedDay.slice(8))}일만 보는 중, 다시 누르면 풀려요)` : "";
  $("count").textContent = `최근 공지 ${notices.length}건 중 ${shown.length}건을 보여 줘요. 앞으로 올 마감 후보는 ${upcoming.length}건이에요.${dayText}`;
  const button = $("download");
  button.disabled = upcoming.length === 0;
  button.textContent = upcoming.length ? `일정 파일(.ics) 받기 (${upcoming.length}건)` : "일정 파일(.ics) 받기";
  button.dataset.ids = upcoming.map((n) => n.id).join(",");
  for (const chip of document.querySelectorAll(".chip")) {
    chip.setAttribute("aria-pressed", String(currentRule().include.includes(chip.dataset.kw)));
  }
}

function toggleChip(keyword) {
  const list = parseKeywords($("include").value);
  const next = list.includes(keyword) ? list.filter((k) => k !== keyword) : [...list, keyword].slice(-3);
  $("include").value = next.join(", ");
  render();
}

function download() {
  const ids = new Set(($("download").dataset.ids || "").split(",").filter(Boolean));
  const picked = notices.filter((n) => ids.has(n.id)).map((n) => ({ ...n, text: n.title, source: n.url }));
  const blob = new Blob([buildIcs(picked, new Date(), "NotiCatch 학과 공지")], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "noticatch-board.ics";
  document.body.append(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

async function main() {
  const chips = $("chips");
  for (const kw of CHIPS) {
    const chip = el("button", "chip", kw);
    chip.type = "button";
    chip.dataset.kw = kw;
    chip.setAttribute("aria-pressed", "false");
    chip.addEventListener("click", () => toggleChip(kw));
    chips.append(chip);
  }
  try {
    const res = await fetch("board-data.json");
    if (!res.ok) throw new Error(String(res.status));
    const data = await res.json();
    notices = data.items.map((n) => ({ ...n, id: seq(n.url) }));
    const ago = relativeTime(data.updated, Date.now());
    $("updated").textContent = `마지막으로 읽어 온 시각: ${data.updated.replace("T", " ").replace("Z", " (UTC)")}${ago ? `, ${ago}` : ""}`;
  } catch (err) {
    $("count").textContent = "공지 데이터를 불러오지 못했어요. 페이지를 새로고침해 주세요.";
    return;
  }
  $("include").addEventListener("input", render);
  $("exclude").addEventListener("input", render);
  $("download").addEventListener("click", download);
  render();
}

main();
