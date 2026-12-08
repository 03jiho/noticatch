import { filterNotices } from "./noticatch-keywords.js";
import { buildIcs, parseKeywords } from "./demo-lib.js";

const $ = (id) => document.getElementById(id);
let notices = [];

function formatDate(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  const days = ["일", "월", "화", "수", "목", "금", "토"];
  const dow = days[new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
  return `${y}.${m}.${d}.(${dow})`;
}

function currentRule() {
  return { include: parseKeywords($("include").value), exclude: parseKeywords($("exclude").value, 10) };
}

function render() {
  const rule = currentRule();
  const shown = filterNotices(notices.map((n) => ({ ...n, title: n.text })), rule);
  const list = $("results");
  list.replaceChildren();
  for (const n of shown) {
    const li = document.createElement("li");
    li.className = "card";
    const text = document.createElement("p");
    text.className = "src-line";
    text.textContent = n.text;
    const row = document.createElement("p");
    row.className = "cand";
    if (n.candidate) {
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = "후보 · 확인 필요";
      row.append(`마감일 후보: ${formatDate(n.candidate)} `, badge);
    } else {
      row.textContent = "마감일을 찾지 못했습니다 (추측하지 않고 비워 둡니다)";
    }
    const link = document.createElement("a");
    link.href = n.source;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "원문 보기";
    li.append(text, row, link);
    list.append(li);
  }
  const withDate = shown.filter((n) => n.candidate).length;
  $("count").textContent = `샘플 ${notices.length}건 중 ${shown.length}건이 맞고, 그중 ${withDate}건에 마감일 후보가 있습니다.`;
  $("download").disabled = withDate === 0;
  $("download").dataset.ids = shown.map((n) => n.id).join(",");
}

function download() {
  const ids = new Set(($("download").dataset.ids || "").split(",").filter(Boolean));
  const picked = notices.filter((n) => ids.has(n.id));
  const blob = new Blob([buildIcs(picked)], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "noticatch-demo.ics";
  document.body.append(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

async function main() {
  try {
    const res = await fetch("demo-data.json");
    if (!res.ok) throw new Error(String(res.status));
    notices = (await res.json()).notices;
  } catch (err) {
    $("count").textContent = "샘플 데이터를 불러오지 못했습니다. 페이지를 새로고침해 주세요.";
    return;
  }
  $("include").addEventListener("input", render);
  $("exclude").addEventListener("input", render);
  $("download").addEventListener("click", download);
  render();
}

main();
