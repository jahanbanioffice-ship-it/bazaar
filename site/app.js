// نمایش گزارش: latest.json و history.json را می‌خواند و صفحه را می‌سازد.
const FA = (n, d = 0) => n == null || isNaN(n) ? "—" :
  Number(n).toLocaleString("fa-IR", { minimumFractionDigits: d, maximumFractionDigits: d });
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const $ = id => document.getElementById(id);
const fmtTime = iso => { try { return new Date(iso).toLocaleString("fa-IR", { dateStyle: "medium", timeStyle: "short" }); } catch { return iso; } };

let REPORT = null, HISTORY = null, chart = null, asset = "gold", range = 66;

async function getJSON(p) {
  const r = await fetch(p + "?t=" + Date.now());
  if (!r.ok) throw new Error(p);
  return r.json();
}

function chg(v) {
  if (v == null) return '<span class="muted">—</span>';
  const cls = v > 0 ? "up" : v < 0 ? "down" : "muted";
  const arrow = v > 0 ? "▲" : v < 0 ? "▼" : "•";
  return `<span class="${cls}">${arrow} ${FA(Math.abs(v), 2)}٪</span>`;
}

// ---------------------------------------------------------------- خلاصه
function renderTiles(r) {
  const m = r.market, t = [];
  const tile = (lbl, val, sub) => `<div class="tile"><div class="lbl">${lbl}</div><div class="val">${val}</div><div class="chg">${sub}</div></div>`;
  const g = m.gold?.stats;
  if (g) t.push(tile("طلا – دلار در اونس", FA(g.last, 1), `روز ${chg(g.chg_1d)} · هفته ${chg(g.chg_1w)}`));
  const im = r.iran;
  if (im) {
    t.push(tile("دلار آزاد – تومان", FA(im.usd), `نوبت قبل ${chg(im.chg_prev)} · هفته ${chg(im.chg_1w)}`));
    if (im.coin) t.push(tile("سکه امامی – تومان", FA(im.coin), `حباب ${im.coin_bubble != null ? FA(im.coin_bubble, 1) + "٪" : "—"}`));
    if (im.gold18) t.push(tile("طلای ۱۸ – گرم/تومان", FA(im.gold18), `حباب ${im.gold18_bubble != null ? FA(im.gold18_bubble, 1) + "٪" : "—"}`));
  } else t.push(tile("دلار آزاد – تومان", "—", '<span class="muted">در این نوبت دریافت نشد</span>'));
  for (const k of ["dxy", "us10y", "brent", "silver", "sp500"]) {
    const s = m[k]?.stats; if (!s) continue;
    t.push(tile(m[k].name, FA(s.last, k === "us10y" ? 2 : 1) + (m[k].unit === "%" ? "٪" : ""), `روز ${chg(s.chg_1d)} · هفته ${chg(s.chg_1w)}`));
  }
  $("tiles").innerHTML = t.join("");

  const go = r.gold_outlook;
  $("quick").innerHTML = `<h3>خلاصهٔ سریع</h3><ul>
    ${g ? `<li>طلا ${FA(g.last, 0)} دلار؛ ${FA(Math.abs(g.chg_ytd ?? 0), 1)}٪ ${g.chg_ytd >= 0 ? "بالاتر" : "پایین‌تر"} از ابتدای سال؛ سقف ۵۲ هفته ${FA(g.hi52)} و کف ${FA(g.lo52)}.</li>` : ""}
    ${go ? `<li>جهت کوتاه‌مدت طلا (تحلیل فنی خودکار): <b>${go.bias}</b> — حمایت ${FA(go.levels.sup1)}، مقاومت ${FA(go.levels.res1)}.</li>` : ""}
    ${(r.iran_text || []).slice(0, 2).map(x => `<li>${esc(x)}</li>`).join("")}
    ${r.news?.[0] ? `<li>مهم‌ترین خبر: ${esc(r.news[0].title_fa || r.news[0].title)}</li>` : ""}
  </ul>`;
}

function seriesFor(a) {
  if (a === "toman") return (HISTORY?.toman || []).filter(x => x.usd).map(x => [x.date.slice(0, 16).replace("T", " "), x.usd]);
  return HISTORY?.market?.[a] || [];
}

function renderChart() {
  if (!window.Chart) return setTimeout(renderChart, 150);
  const data = seriesFor(asset).slice(asset === "toman" ? -range * 4 : -range);
  const css = getComputedStyle(document.documentElement);
  const accent = css.getPropertyValue("--accent").trim(), ink2 = css.getPropertyValue("--ink2").trim(), line = css.getPropertyValue("--line").trim();
  const names = { gold: "طلا (دلار)", toman: "دلار آزاد (تومان)", dxy: "شاخص دلار", brent: "نفت برنت (دلار)", us10y: "بازده ۱۰ ساله (٪)" };
  $("chartNote").textContent = data.length < 2
    ? (asset === "toman" ? "نمودار تومان با هر اجرای برنامه کامل‌تر می‌شود (داده از اولین اجرا ذخیره می‌شود)." : "داده‌ای برای نمایش نیست.")
    : `${names[asset]} · ${FA(data.length)} نقطه`;
  chart?.destroy();
  chart = new Chart($("chart"), {
    type: "line",
    data: { labels: data.map(x => x[0]), datasets: [{ label: names[asset], data: data.map(x => x[1]), borderColor: accent, borderWidth: 2, pointRadius: 0, pointHoverRadius: 5, tension: .25, fill: false }] },
    options: {
      maintainAspectRatio: false, animation: false,
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { display: false }, tooltip: { rtl: true, callbacks: { label: c => " " + FA(c.parsed.y, asset === "us10y" ? 2 : 1) } } },
      scales: {
        x: { ticks: { color: ink2, maxTicksLimit: 6, maxRotation: 0 }, grid: { display: false } },
        y: { position: "right", ticks: { color: ink2, callback: v => FA(v) }, grid: { color: line } }
      }
    }
  });
}

// ---------------------------------------------------------------- اخبار
function renderNews(r) {
  const groups = {};
  (r.news || []).forEach(n => (groups[n.category] ||= []).push(n));
  let h = `<p class="muted small">تیتر و بخش کوتاهی از متن اصلی انگلیسی همراه ترجمهٔ فارسی. متن کامل و عکس هر خبر را در لینک منبع ببین.</p>`;
  if (!r.news?.length) h += `<div class="card muted">در این نوبت خبری دریافت نشد.</div>`;
  for (const [cat, items] of Object.entries(groups)) {
    h += `<h2>${esc(cat)}</h2>`;
    for (const n of items) {
      const en = n.lang === "en";
      h += `<article class="news">
        <div class="meta"><span class="chip">${esc(n.source)}</span><span>${fmtTime(n.published)}</span></div>
        <div class="fa-title">${esc(n.title_fa || n.title)}</div>
        ${n.summary_fa && en ? `<div>${esc(n.summary_fa)}</div>` : (!en && n.summary ? `<div>${esc(n.summary)}</div>` : "")}
        ${en ? `<div class="en"><b>${esc(n.title)}</b>${n.summary ? `<br>“${esc(n.summary)}”` : ""}</div>` : ""}
        <div class="impact">${esc(n.impact)}</div>
        <div class="small" style="margin-top:6px"><a href="${esc(n.link)}" target="_blank" rel="noopener">مشاهدهٔ خبر اصلی، عکس و متن کامل ←</a></div>
      </article>`;
    }
  }
  $("news").innerHTML = h;
}

function renderPolitics(r) {
  const items = r.politics || [];
  let h = `<h2>اخبار سیاسی و جنگ</h2><p class="muted small">از BBC، رویترز، AP، الجزیره، نیویورک‌تایمز، گاردین، وال‌استریت ژورنال، فرانس۲۴، NPR، بلومبرگ و ایران اینترنشنال. متن کامل و عکس را در لینک منبع ببین.</p>`;
  if (!items.length) h += `<div class="card muted">در این نوبت خبر تازه‌ای پیدا نشد.</div>`;
  let last = null;
  for (const n of items) {
    if (n.kind !== last) { last = n.kind; h += `<h2>${n.kind === "war" ? "⚔️ جنگ و درگیری" : "🏛 سیاست و دیپلماسی"}</h2>`; }
    const en = n.lang === "en";
    h += `<article class="news">
    <div class="meta"><span class="chip">${esc(n.source)}</span><span>${fmtTime(n.published)}</span></div>
    <div class="fa-title">${esc(n.title_fa || n.title)}</div>
    ${n.summary_fa ? `<div>${esc(n.summary_fa)}</div>` : ""}
    ${en ? `<div class="en"><b>${esc(n.title)}</b>${n.summary ? `<br>“${esc(n.summary)}”` : ""}</div>` : ""}
    <div class="impact">${esc(n.impact)}</div>
    <div class="small" style="margin-top:6px"><a href="${esc(n.link)}" target="_blank" rel="noopener">مشاهدهٔ خبر اصلی، عکس و متن کامل ←</a></div>
  </article>`;
  }
  $("politics").innerHTML = h;
}

function renderCnn(r) {
  const items = r.cnn || [];
  let h = `<h2>اخبار CNN</h2><p class="muted small">تیتر و بخش کوتاهی از متن اصلی انگلیسی همراه ترجمهٔ فارسی. متن کامل و عکس را در لینک CNN ببین.</p>`;
  if (!items.length) h += `<div class="card muted">در این نوبت خبر تازه‌ای از CNN دریافت نشد.</div>`;
  for (const n of items) h += `<article class="news">
    <div class="meta"><span class="chip">${esc(n.source)}</span><span>${fmtTime(n.published)}</span><span class="chip">${esc(n.category)}</span></div>
    <div class="fa-title">${esc(n.title_fa || n.title)}</div>
    ${n.summary_fa ? `<div>${esc(n.summary_fa)}</div>` : ""}
    <div class="en"><b>${esc(n.title)}</b>${n.summary ? `<br>“${esc(n.summary)}”` : ""}</div>
    <div class="impact">${esc(n.impact)}</div>
    <div class="small" style="margin-top:6px"><a href="${esc(n.link)}" target="_blank" rel="noopener">مشاهدهٔ خبر در CNN ←</a></div>
  </article>`;
  $("cnn").innerHTML = h;
}

// ---------------------------------------------------------------- تحلیلگران
function renderAnalysts(r) {
  const rows = (r.analysts || []).map(a => `<tr>
    <td><b>${esc(a.analyst)}</b><div class="muted small">${fmtTime(a.published)}</div></td>
    <td>${esc(a.title_fa || "")}<div class="en small"><a href="${esc(a.link)}" target="_blank" rel="noopener">${esc(a.title)}</a> — ${esc(a.source)}</div></td></tr>`).join("");
  $("analysts").innerHTML = `<h2>تازه‌ترین دیدگاه‌های تحلیلگران (۷ روز اخیر)</h2>
    <p class="muted small">تیترهای خبری دربارهٔ بانک‌ها و اقتصاددان‌های برجسته، با ترجمه. یادت باشد پیش‌بینی بانک‌ها در سال ۲۰۲۶ بارها از بازار عقب ماند و اصلاح شد؛ جهت کلی را ببین، نه عدد دقیق را.</p>
    <div class="card" style="overflow-x:auto">${rows ? `<table><tr><th>تحلیلگر</th><th>دیدگاه / خبر</th></tr>${rows}</table>` : '<span class="muted">موردی پیدا نشد.</span>'}</div>`;
}

// ---------------------------------------------------------------- تحلیل
function md(s) { // مارک‌داون ساده برای خروجی Gemini
  return esc(s).replace(/^### (.*)$/gm, "<h3>$1</h3>").replace(/^## (.*)$/gm, "<h3>$1</h3>")
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/^\s*[-*] (.*)$/gm, "<li>$1</li>")
    .replace(/(<li>.*<\/li>\n?)+/g, m => `<ul>${m}</ul>`).replace(/\n{2,}/g, "<br>");
}

function renderAnalysis(r) {
  const go = r.gold_outlook; let h = "";
  if (r.ai_analysis) h += `<div class="card ai"><h2>تحلیل هوشمند</h2>${md(r.ai_analysis)}</div>`;
  if (go) {
    h += `<div class="card"><h2>طلا – تحلیل فنی خودکار</h2>
      <p>جهت کوتاه‌مدت: <b>${go.bias}</b> (امتیاز ${FA(go.score, 1)} از ‎-۵ تا ‎+۵)</p>
      <ul>${go.reasons.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
      <h3>سطح‌های کلیدی (دلار)</h3>
      <table><tr><th>مقاومت ۲</th><th>مقاومت ۱</th><th>حمایت ۱</th><th>حمایت ۲</th></tr>
      <tr><td>${FA(go.levels.res2)}</td><td>${FA(go.levels.res1)}</td><td>${FA(go.levels.sup1)}</td><td>${FA(go.levels.sup2)}</td></tr></table>
      <h3>سناریوها (۲ تا ۶ هفته)</h3>
      ${go.scenarios.map(s => `<div><b>${s.name}</b> — ${FA(s.prob)}٪<div class="bar"><span style="width:${s.prob}%"></span></div><div class="small muted" style="margin-top:-6px;margin-bottom:10px">${esc(s.text)}</div></div>`).join("")}
    </div>`;
  }
  h += `<div class="card"><h2>دلار به تومان و بازار داخلی</h2><ul>${(r.iran_text || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>`;
  const g = r.market?.gold?.stats;
  if (g) h += `<div class="card"><h2>شاخص‌های فنی طلا</h2><table>
    <tr><th>میانگین ۲۰ روزه</th><td>${FA(g.sma20)}</td><th>میانگین ۵۰ روزه</th><td>${FA(g.sma50)}</td></tr>
    <tr><th>میانگین ۲۰۰ روزه</th><td>${FA(g.sma200)}</td><th>RSI ۱۴</th><td>${FA(g.rsi14, 1)}</td></tr>
    <tr><th>نوسان سالانه‌شده (۲۰ روز)</th><td>${FA(g.vol20, 1)}٪</td><th>تغییر ماهانه</th><td>${chg(g.chg_1m)}</td></tr></table></div>`;
  $("analysis").innerHTML = h;
}

// ---------------------------------------------------------------- آرشیو
async function renderArchive() {
  try {
    const idx = await getJSON("data/archive/index.json");
    $("archive").innerHTML = `<h2>گزارش‌های قبلی</h2><div class="card arch">${idx.map(x => `<a href="#" data-f="${esc(x.file)}">${esc(x.title)}</a>`).join("")}</div>`;
    $("archive").querySelectorAll("a[data-f]").forEach(a => a.onclick = async e => {
      e.preventDefault();
      const rep = await getJSON("data/archive/" + a.dataset.f);
      showReport(rep, true); switchTab("summary");
    });
  } catch { $("archive").innerHTML = '<div class="card muted">هنوز آرشیوی وجود ندارد.</div>'; }
}

// ---------------------------------------------------------------- کلی
function showReport(r, fromArchive = false) {
  REPORT = r;
  $("title").textContent = r.title;
  $("updated").textContent = "به‌روزرسانی: " + fmtTime(r.generated_utc);
  $("disclaimer").textContent = r.disclaimer;
  $("archiveNote").classList.toggle("hidden", !fromArchive);
  $("archiveNote").innerHTML = fromArchive ? 'در حال دیدن گزارش آرشیوی. <a href="#" id="backLatest">برگشت به آخرین گزارش</a>' : "";
  if (fromArchive) $("backLatest").onclick = e => { e.preventDefault(); load(); };
  renderTiles(r); renderPolitics(r); renderNews(r); renderCnn(r); renderAnalysts(r); renderAnalysis(r); renderChart();
}

function switchTab(t) {
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b.dataset.tab === t));
  document.querySelectorAll(".panel").forEach(p => p.classList.toggle("active", p.id === t));
  if (t === "summary") renderChart();
  window.scrollTo({ top: 0 });
}

async function load() {
  try {
    [REPORT, HISTORY] = await Promise.all([getJSON("data/latest.json"), getJSON("data/history.json")]);
    showReport(REPORT);
  } catch (e) {
    $("updated").textContent = "هنوز گزارشی ساخته نشده است. اولین اجرای برنامه را از بخش Actions در GitHub بزن.";
  }
  renderArchive();
}

document.querySelectorAll(".tab").forEach(b => b.onclick = () => switchTab(b.dataset.tab));
$("assetSel").onclick = e => { const a = e.target.dataset.a; if (!a) return; asset = a; [...$("assetSel").children].forEach(b => b.classList.toggle("on", b === e.target)); renderChart(); };
$("rangeSel").onclick = e => { const r = e.target.dataset.r; if (!r) return; range = +r; [...$("rangeSel").children].forEach(b => b.classList.toggle("on", b === e.target)); renderChart(); };
$("reload").onclick = load;
matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", renderChart);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
load();
