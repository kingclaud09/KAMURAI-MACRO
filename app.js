"use strict";
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const ARROWS = { up: ["▲", "Up"], down: ["▼", "Down"], flat: ["▬", "Flat"] };
const arrow = (a) => a ? `<span class="arr ${a}">${ARROWS[a][0]} ${ARROWS[a][1]}</span>`
  : `<span class="arr none">no arrow yet</span>`;

const NAV = [["index", "Home"], ["red", "Red Folder"], ["calendar", "Calendar"],
  ["inflation", "Inflation"], ["employment", "Jobs"], ["fed", "Fed"], ["growth", "Growth"],
  ["consumer", "Consumer"], ["manufacturing", "Business"], ["housing", "Housing"],
  ["trade", "Trade"], ["energy", "Energy"], ["earnings", "Earnings"], ["help", "Add Actuals"]];

/* GitHub link to edit manual.csv, worked out from the site's own address */
function editLink() {
  const h = location.hostname;
  if (!h.endsWith(".github.io")) return null;
  const user = h.split(".")[0];
  const first = location.pathname.split("/").filter(Boolean)[0];
  const repo = first && !first.endsWith(".html") ? first : h;
  return `https://github.com/${user}/${repo}/edit/main/manual.csv`;
}
const editButton = () => editLink()
  ? `<a class="btn" href="${editLink()}" target="_blank" rel="noopener">✎ Open manual.csv on GitHub</a>`
  : `<p class="muted">On your live GitHub site, a button to edit manual.csv appears here.</p>`;

function row(e) {
  const sub = e.error ? `<span class="err">${esc(e.error)}</span>`
    : e.value === null ? (e.manual ? "Type it in: see Add Actuals" : "Waiting for data")
    : `${esc(e.date)}${e.manual ? " · typed in" : ""}`;
  return `<a class="row" href="event.html?id=${encodeURIComponent(e.id)}">
    <span><b>${esc(e.name)}</b>${e.red ? '<i class="red">RED</i>' : ""}<small>${sub}</small></span>
    <span class="right"><strong>${esc(e.value ?? "—")}</strong>${arrow(e.arrow)}</span></a>`;
}

const tally = (list) => ["up", "down", "flat"].map((a) => {
  const n = list.filter((e) => e.arrow === a).length;
  return n ? `<span class="arr ${a}">${ARROWS[a][0]}${n}</span>` : "";
}).join(" ");

function chart(history) {
  const pts = history.filter((h) => typeof h.value === "number");
  if (pts.length < 2) return "";
  const vals = pts.map((p) => p.value);
  const lo = Math.min(...vals), hi = Math.max(...vals), span = hi - lo || 1;
  const x = (i) => 8 + (i * 584) / (pts.length - 1);
  const y = (v) => 170 - ((v - lo) / span) * 150;
  const line = pts.map((p, i) => `${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(" ");
  return `<div class="card"><svg viewBox="0 0 600 190" role="img" aria-label="History chart">
    <polygon points="8,180 ${line} 592,180" class="fill"/>
    <polyline points="${line}" class="line"/>
    <circle cx="${x(pts.length - 1)}" cy="${y(vals[vals.length - 1])}" r="6" class="dot"/></svg>
    <div class="axis"><span>${esc(pts[0].date)}</span><span>${esc(pts[pts.length - 1].date)}</span></div></div>`;
}

const when = (s) => {
  const t = new Date(s);
  return isNaN(t) ? esc(s) : t.toLocaleString(undefined,
    { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};

/* the date to type: the next month or quarter for monthly data, today otherwise */
function nextDate(e) {
  const t = new Date();
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const step = e.freq === "m" ? 1 : e.freq === "q" ? 3 : 0;
  if (!step) return iso(t);
  if (e.iso) {
    const [y, m] = e.iso.split("-").map(Number);
    return iso(new Date(y, m - 1 + step, 1));
  }
  const month = e.freq === "q" ? Math.floor(t.getMonth() / 3) * 3 : t.getMonth();
  return iso(new Date(t.getFullYear(), month - step, 1));
}

const PAGES = {
  home(data) {
    const idx = data.indices.map((i) => `<div class="card idx"><small>${esc(i.name)}</small>
      <strong>${esc(i.close ?? "—")}</strong>
      ${i.change === null ? '<span class="arr none">—</span>'
        : `<span class="arr ${i.change > 0 ? "up" : i.change < 0 ? "down" : "flat"}">${i.change > 0 ? "▲" : i.change < 0 ? "▼" : "▬"} ${Math.abs(i.change)}%</span>`}
      <small>${esc(i.date ?? "")}</small></div>`).join("");
    const reds = data.events.filter((e) => e.red);
    const secs = data.sections.map(([id, name]) => {
      const list = data.events.filter((e) => e.section === id);
      return `<a class="row" href="${id}.html"><span><b>${esc(name)}</b><small>${list.length} events</small></span>
        <span class="right tally">${tally(list)} <span class="chev">›</span></span></a>`;
    }).join("");
    return `<div class="indices">${idx}</div>
      <a class="row feature" href="red.html"><span><b>Red Folder</b><small>The ones that move US30 most</small></span>
      <span class="right tally">${tally(reds)} <span class="chev">›</span></span></a>
      <h2>Sections</h2><div class="list">${secs}</div>`;
  },
  section(data) {
    const id = document.body.dataset.section;
    const list = data.events.filter((e) => e.section === id);
    const name = data.sections.find((s) => s[0] === id)[1];
    return `<h1>${esc(name)}</h1><p class="tally">${tally(list)}</p><div class="list">${list.map(row).join("")}</div>`;
  },
  red(data) {
    const list = data.events.filter((e) => e.red);
    return `<h1>Red Folder</h1><p class="tally">${tally(list)}</p><div class="list">${list.map(row).join("")}</div>`;
  },
  calendar(data) {
    const items = data.calendar.filter((c) => c.impact === "High" || c.impact === "Medium");
    const body = items.map((c) => {
      const inner = `<span><b>${esc(c.title)}</b>${c.impact === "High" ? '<i class="red">RED</i>' : '<i class="orange">MED</i>'}
        <small>${when(c.when)}</small></span><span class="right"><strong>${esc(c.forecast || "—")}</strong>
        <small>prev ${esc(c.previous || "—")}</small></span>`;
      return c.event ? `<a class="row" href="event.html?id=${encodeURIComponent(c.event)}">${inner}</a>`
        : `<div class="row">${inner}</div>`;
    }).join("");
    return `<h1>This Week (USD)</h1><p class="muted">Forecast on the right, from Forex Factory. Times are your device's time.</p>
      <div class="list">${body || '<div class="card">No calendar loaded yet.</div>'}</div>`;
  },
  event(data) {
    const e = data.events.find((x) => x.id === new URLSearchParams(location.search).get("id"));
    if (!e) return `<h1>Not found</h1><p><a href="index.html">Back home</a></p>`;
    const hist = e.history.slice().reverse().map((h) =>
      `<tr><td>${esc(h.date)}</td><td>${esc(h.text)}</td></tr>`).join("");
    const fc = e.forecasts.map((f) => `<tr><td>${esc(f.when.slice(0, 10))}</td><td>${esc(f.title)}</td>
      <td>${esc(f.forecast || "—")}</td><td>${esc(f.previous || "—")}</td></tr>`).join("");
    const suggested = nextDate(e);
    return `<a class="back" href="${e.section}.html">‹ Back</a>
      <h1>${esc(e.name)}${e.red ? '<i class="red">RED</i>' : ""}</h1>
      <div class="card"><div class="big">${esc(e.value ?? "—")} ${arrow(e.arrow)}</div>
      <p class="muted">${esc(e.date ?? "")}</p><p>${esc(e.compare)}</p>
      ${e.error ? `<p class="err">${esc(e.error)}</p>` : ""}</div>
      ${chart(e.history)}
      ${hist ? `<table><tr><th>Period</th><th>Actual</th></tr>${hist}</table>` : ""}
      ${fc ? `<h2>Forecasts saved</h2><table><tr><th>Release</th><th>Item</th><th>Fcst</th><th>Prev</th></tr>${fc}</table>` : ""}
      <h2>Type in a number</h2><div class="card">
      <p>Add this line at the bottom of manual.csv, changing the date and value:</p>
      <code id="line">${esc(e.id)},${suggested},${e.name.match(/Statement|Press|Minutes|Speakers/) ? "Neutral" : e.id === "guidance" ? "Unchanged" : e.id === "earnings_season" ? "Q4" : "NUMBER"}</code>
      <p><button class="btn" id="copy">Copy line</button></p>${editButton()}</div>`;
  },
  help(data) {
    const manual = data.events.filter((e) => data.manualIds.includes(e.id));
    const rows = manual.map((e) => `<tr><td>${esc(e.name)}</td><td><code>${esc(e.id)}</code></td></tr>`).join("");
    const all = data.events.map((e) => `<tr><td>${esc(e.name)}</td><td><code>${esc(e.id)}</code></td></tr>`).join("");
    const warn = data.warnings.length
      ? `<div class="card warn"><b>Problems found in the last update</b><ul>${data.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : "";
    return `<h1>Add Actuals</h1>${warn}
      <div class="card"><ol>
      <li>Tap the button below (sign in to GitHub).</li>
      <li>Go to the last line and press Enter.</li>
      <li>Type <code>event,date,actual</code></li>
      <li>Press <b>Commit changes</b>.</li>
      <li>Wait about 2 minutes, then tap Refresh.</li></ol>${editButton()}</div>
      <h2>Examples (made-up numbers)</h2>
      <div class="card"><code>ism_mfg,2027-01-01,50.0<br>nahb,2027-01-01,40<br>challenger,2027-01-01,70<br>fomc_statement,2027-01-27,Hawkish<br>guidance,2027-01-15,Raised</code></div>
      <div class="card"><p><b>Date</b> = what the number is for. January's ISM is <code>2027-01-01</code>. For weekly data use the week-ending date. For Fed events use the day.</p>
      <p><b>Value</b> = number only, no commas. <code>K</code>, <code>M</code> and <code>%</code> are fine.</p>
      <p><b>Tone</b> = Hawkish, Neutral or Dovish. <b>Guidance</b> = Raised, Unchanged or Lowered.</p>
      <p><b>Arrows</b> need history: add the last 4 readings the first time (8 for weekly ones).</p>
      <p><b>Wrong entry?</b> Edit or delete that line and commit again.</p></div>
      <h2>Events you type in</h2><table><tr><th>Event</th><th>Code</th></tr>${rows}</table>
      <details><summary>Every event code</summary><table>${all}</table></details>`;
  },
};

const MANUAL_IDS = ["challenger", "fomc_statement", "fed_presser", "fomc_minutes", "fed_speakers",
  "cb_confidence", "ism_mfg", "ism_services", "sp_mfg", "sp_services", "chicago_pmi",
  "pending_sales", "nahb", "mortgage_apps", "tic", "api_crude", "earnings_season", "eps",
  "revenue", "guidance"];

async function start() {
  const page = document.body.dataset.page;
  const here = page === "section" ? document.body.dataset.section : page === "home" ? "index" : page;
  $("#nav").innerHTML = NAV.map(([f, n]) =>
    `<a href="${f}.html"${f === here ? ' class="on"' : ""}>${n}</a>`).join("");
  const on = $("#nav .on");
  if (on) $("#nav").scrollLeft = on.offsetLeft - 16;
  $("#refresh").onclick = () => location.reload();
  try {
    const res = await fetch(`data.json?t=${Date.now()}`, { cache: "no-store" });
    if (!res.ok) throw new Error(res.status);
    const data = await res.json();
    data.manualIds = MANUAL_IDS;
    $("#stamp").textContent = data.updated
      ? `Updated ${when(data.updated)}` : "Not updated yet: run the workflow on GitHub";
    $("#app").innerHTML = PAGES[page](data);
    const copy = $("#copy");
    if (copy) copy.onclick = () => navigator.clipboard.writeText($("#line").textContent)
      .then(() => { copy.textContent = "Copied"; }, () => { copy.textContent = "Select and copy it by hand"; });
  } catch (err) {
    $("#app").innerHTML = `<div class="card">Could not load the data. If you opened the file directly from your
      computer, run <code>python -m http.server</code> in the folder and open
      <code>localhost:8000</code>.</div>`;
  }
}
start();
