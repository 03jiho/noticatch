import { filterNotices } from "./noticatch-keywords.js";
import { buildIcs, parseKeywords } from "./demo-lib.js";

const $ = (id) => document.getElementById(id);
let notices = [];

function toDay(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
}

function todayIso() {
  const t = new Date();
  const mm = String(t.getMonth() + 1).padStart(2, "0");
  const dd = String(t.getDate()).padStart(2, "0");
  return `${t.getFullYear()}-${mm}-${dd}`;
}

function formatDate(iso) {
  const days = ["일", "월", "화", "수", "목", "금", "토"];
  const d = toDay(iso);
  return `${d.getFullYear()}.${d.getMonth() + 1}.${d.getDate()}.(${days[d.getDay()]})`;
}

function seq(url) {
  const m = /board_seq=(\d+)/.exec(url);
  return m ? m[1] : url.slice(-12);
}

function currentRule() {
  return { include: parseKeywords($("include").value), exclude: parseKeywords($("exclude").value, 10) };
}

function isUpcoming(n) {
  return Boolean(n.candidate) && n.candidate >= todayIso();
}

function render() {
  const shown = filterNotices(notices, currentRule());
  const list = $("results");
  list.replaceChildren();
  for (const n of shown) {
    const li = document.createElement("li");
    li.className = "card";
    const title = document.createElement("p");
    title.className = "src-line";
    title.textContent = n.title;
    const row = document.createElement("p");
    row.className = "cand";
    if (n.candidate) {
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = "후보 · 확인 필요";
      const past = isUpcoming(n) ? "" : " (이미 지난 날짜)";
      row.append(`마감일 후보: ${formatDate(n.candidate)}${past} `, badge);
    } else {
      row.textContent = "마감일을 찾지 못했습니다 (추측하지 않고 비워 둡니다)";
    }
    li.append(title, row);
    if (n.candidate && n.evidence && n.evidence !== n.title) {
      const ev = document.createElement("p");
      ev.className = "hint";
      ev.textContent = `근거: ${n.evidence}`;
      li.append(ev);
    }
    const link = document.createElement("a");
    link.href = n.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "원문 보기";
    li.append(link);
    list.append(li);
  }
  const upcoming = shown.filter(isUpcoming).length;
  $("count").textContent = `최근 공지 ${notices.length}건 중 ${shown.length}건이 맞고, 앞으로 올 마감일 후보는 ${upcoming}건입니다.`;
  $("download").disabled = upcoming === 0;
  $("download").dataset.ids = shown.filter(isUpcoming).map((n) => n.id).join(",");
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
  try {
    const res = await fetch("board-data.json");
    if (!res.ok) throw new Error(String(res.status));
    const data = await res.json();
    notices = data.items.map((n) => ({ ...n, id: seq(n.url) }));
    $("updated").textContent = `마지막으로 읽어 온 시각: ${data.updated.replace("T", " ").replace("Z", " (UTC)")}`;
  } catch (err) {
    $("count").textContent = "공지 데이터를 불러오지 못했습니다. 페이지를 새로고침해 주세요.";
    return;
  }
  $("include").addEventListener("input", render);
  $("exclude").addEventListener("input", render);
  $("download").addEventListener("click", download);
  render();
}

main();
