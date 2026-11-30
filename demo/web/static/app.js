"use strict";
const ARMS = ["luna", "sonnet", "opus"];
const NAME = { luna: "GPT-6 Luna", sonnet: "Claude Sonnet 5.5", opus: "Claude Opus 5.5" };
const SHORT = { luna: "Luna", sonnet: "Sonnet", opus: "Opus" };
const ROLE = { luna: "Small and cheap. No extended reasoning.", sonnet: "Mid tier. Medium reasoning effort.", opus: "Strongest tested. Medium reasoning effort." };
const COLOR = { luna: "var(--luna)", sonnet: "var(--sonnet)", opus: "var(--opus)", routed: "var(--routed)" };
const POINTS = ["L50", "L60", "L70", "L80", "L86"];

const TOKEN = (document.querySelector("meta[name=demo-token]") || {}).content || "";
const S = { mode: "recorded", live: null, liveRes: {}, ov: null, curve: {}, source: "gold", point: "L50", ds: "banking77", data: null, seq: [], k: 0, timer: null, filter: "all" };

const $ = (id) => document.getElementById(id);
function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v; else if (k === "style") e.style.cssText = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v);
  }
  for (const c of kids.flat()) if (c != null) e.append(c.nodeType ? c : document.createTextNode(String(c)));
  return e;
}
const pct = (x, d = 1) => (100 * x).toFixed(d) + "%";
const usd = (x) => (x >= 0.995 ? "$" + x.toFixed(2) : x >= 0.01 ? "$" + x.toFixed(3) : "$" + x.toFixed(5));
const ms = (x) => (x >= 1000 ? (x / 1000).toFixed(2) + " s" : Math.round(x) + " ms");
const sgn = (x, d = 1) => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toFixed(d);
const lamText = (l) => (l == null ? "∞" : "$" + (+l).toFixed(2));
async function post(path, body) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json", "X-Demo-Token": TOKEN }, body: JSON.stringify(body || {}) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
async function api(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  return r.json();
}

/* ---------------------------------------------------------------- boot */
async function boot() {
  try {
    S.ov = await api("/api/overview");
    for (const s of ["gold", "judge"]) S.curve[s] = await api("/api/curve?source=" + s);
  } catch (e) {
    $("badges").replaceChildren(h("span", { class: "badge" }, "Could not load data: " + e.message));
    return;
  }
  const ov = S.ov;
  $("badges").replaceChildren(
    h("span", { class: "badge" }, h("b", {}, ov.n_items.toLocaleString()), " held-out requests, 9 datasets"),
    h("span", { class: "badge" }, "Router ", h("b", {}, "v3"), " · frozen before the held-out read"),
    h("span", { class: "badge" }, "Checked against ", h("b", {}, "committed result files"), " at startup"),
  );
  renderModels(); renderTicks(); wireControls(); fillDatasetSelect(); wireLive(); wireCustom();
  renderDial(); await refreshLive(); await loadItems();
}

function renderModels() {
  const p = S.ov.pooled_arms;
  $("modelcards").replaceChildren(...ARMS.map((a) => h("div", { class: "card model" },
    h("h3", {}, h("span", { class: "dot", style: "background:" + COLOR[a] }), NAME[a]),
    h("div", { class: "role" }, ROLE[a]),
    h("div", { class: "kv" }, h("span", {}, "Accuracy"), h("b", {}, pct(p[a].accuracy))),
    h("div", { class: "kv" }, h("span", {}, "Answer cost, all requests"), h("b", {}, usd(p[a].usd))),
    h("div", { class: "kv" }, h("span", {}, "Median latency (mean of 9)"), h("b", {}, ms(p[a].p50_ms_mean))),
    h("div", { class: "kv" }, h("span", {}, "Cost as share of Opus"), h("b", {}, pct(p[a].usd / p.opus.usd, 1))),
  )));
}

function renderTicks() {
  const lam = S.ov.lambdas;
  $("ticks").replaceChildren(...POINTS.map((p, i) => h("span", { "data-i": i }, p)));
}

function wireControls() {
  $("srcseg").addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    S.source = b.dataset.v;
    for (const x of $("srcseg").children) x.setAttribute("aria-pressed", x === b);
    renderDial(); await loadItems();
  });
  $("dialrange").addEventListener("input", async (e) => {
    S.point = POINTS[+e.target.value]; renderDial(); await loadItems();
  });
  $("dssel").addEventListener("change", async (e) => { S.ds = e.target.value; await loadItems(); });
  $("filt").addEventListener("change", (e) => { S.filter = e.target.value; rebuildSeq(); });
  $("next").addEventListener("click", () => step(1));
  $("prev").addEventListener("click", () => step(-1));
  $("play").addEventListener("click", togglePlay);
  $("speed").addEventListener("change", () => { if (S.timer) { stop(); start(); } });
}
function fillDatasetSelect() {
  $("dssel").replaceChildren(...S.ov.datasets.map((d) => h("option", { value: d.id }, d.label + " (" + d.n + ")")));
  $("dssel").value = S.ds;
}

/* ---------------------------------------------------------------- dial */
function lamExplain(p, lam) {
  if (lam == null) return "λ = ∞. Cost no longer counts against a model: for each category the rule picks whichever model gained most accuracy on the dev set, and the cheaper one on ties.";
  return `λ = ${lamText(lam)}. A model is worth its extra cost only if it buys one accuracy point for no more than ${lamText(lam)} per 1,000 answers. Lower λ is stricter about cost.`;
}
function renderDial() {
  const c = S.curve[S.source], cur = c[S.point], P = cur.pooled, ov = S.ov.pooled_arms;
  const i = POINTS.indexOf(S.point);
  $("dialrange").value = i;
  for (const t of $("ticks").children) t.classList.toggle("on", +t.dataset.i === i);
  const same = i > 0 && JSON.stringify(c[POINTS[i - 1]].pooled.mix) === JSON.stringify(P.mix) && c[POINTS[i - 1]].pooled.usd === P.usd;
  $("dialnote").textContent = lamExplain(S.point, cur.lambda) + (same ? " This is the same policy as " + POINTS[i - 1] + ": nothing more is worth buying." : "");
  $("judgewarn").classList.toggle("hide", S.source !== "judge");

  const dOpus = P.points_below_opus, cOpus = P.cost_saved_vs_opus_pct;
  const mixTot = P.mix.luna + P.mix.sonnet + P.mix.opus;
  $("stats").replaceChildren(
    stat("Routed accuracy", pct(P.accuracy), `Opus ${pct(ov.opus.accuracy)} · Sonnet ${pct(ov.sonnet.accuracy)}`),
    stat("Routed answer cost", usd(P.usd), `Opus ${usd(ov.opus.usd)} · Sonnet ${usd(ov.sonnet.usd)}`),
    stat("Against always-Opus", (dOpus > 0 ? "−" : "+") + Math.abs(dOpus).toFixed(1) + " pts", cOpus >= 0 ? cOpus.toFixed(1) + "% cheaper" : Math.abs(cOpus).toFixed(1) + "% more expensive"),
    stat("Against always-Sonnet", sgn(P.points_vs_sonnet) + " pts", P.cost_vs_sonnet_pct >= 0 ? P.cost_vs_sonnet_pct.toFixed(1) + "% more expensive" : Math.abs(P.cost_vs_sonnet_pct).toFixed(1) + "% cheaper"),
    h("div", { class: "stat" }, h("div", { class: "k" }, "Where requests went"), mixBar(P.mix, "height:14px;margin:10px 0 6px"),
      h("div", { class: "s" }, `Luna ${P.mix.luna} · Sonnet ${P.mix.sonnet} · Opus ${P.mix.opus}`)),
  );
  const up = P.points_vs_sonnet, cs = P.cost_vs_sonnet_pct;
  $("sentence").textContent =
    `At ${S.point} the router gives up ${Math.abs(dOpus).toFixed(1)} accuracy point${Math.abs(dOpus) === 1 ? "" : "s"} against always-Opus and removes ${cOpus.toFixed(1)}% of its answer bill. ` +
    (cs > 0
      ? `Compared with always-Sonnet it is ${sgn(up)} points at ${cs.toFixed(0)}% higher cost, so it only pays off if those points matter to you.`
      : `Compared with always-Sonnet it is ${sgn(up)} points at ${Math.abs(cs).toFixed(0)}% lower cost.`);
  renderChart(); renderTable();
}
function stat(k, v, s) { return h("div", { class: "stat" }, h("div", { class: "k" }, k), h("div", { class: "v" }, v), h("div", { class: "s" }, s)); }
function mixBar(mix, style) {
  const t = mix.luna + mix.sonnet + mix.opus || 1;
  return h("div", { class: "mixbar", style: style || "" }, ...ARMS.map((a) => h("i", { style: `width:${100 * mix[a] / t}%;background:${COLOR[a]}`, title: `${SHORT[a]} ${mix[a]}` })));
}

function renderChart() {
  const svg = $("chart"), W = 760, H = 380, m = { l: 56, r: 20, t: 16, b: 46 };
  const ov = S.ov.pooled_arms, cv = S.curve[S.source];
  const pts = POINTS.map((p) => ({ p, x: cv[p].pooled.usd, y: 100 * cv[p].pooled.accuracy }));
  const xs = [...ARMS.map((a) => ov[a].usd), ...pts.map((q) => q.x)], ys = [...ARMS.map((a) => 100 * ov[a].accuracy), ...pts.map((q) => q.y)];
  const xmax = Math.ceil(Math.max(...xs) / 5) * 5, ymin = Math.floor(Math.min(...ys) / 5) * 5 - 0, ymax = Math.ceil(Math.max(...ys) / 5) * 5;
  const X = (v) => m.l + (v / xmax) * (W - m.l - m.r), Y = (v) => H - m.b - ((v - ymin) / (ymax - ymin)) * (H - m.t - m.b);
  const n = (t, a, txt) => { const e = document.createElementNS("http://www.w3.org/2000/svg", t); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); if (txt != null) e.textContent = txt; return e; };
  svg.replaceChildren();
  for (let v = ymin; v <= ymax; v += 5) { svg.append(n("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: "axis" }), n("text", { x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, v + "%")); }
  for (let v = 0; v <= xmax; v += 5) svg.append(n("text", { x: X(v), y: H - m.b + 18, "text-anchor": "middle" }, "$" + v));
  svg.append(n("text", { x: (W + m.l) / 2, y: H - 6, "text-anchor": "middle" }, "Answer cost for all 2,697 requests (USD)"),
    n("text", { x: 14, y: (H - m.b) / 2, "text-anchor": "middle", transform: `rotate(-90 14 ${(H - m.b) / 2})` }, "Mean accuracy over 9 datasets"));
  svg.append(n("polyline", { points: pts.map((q) => X(q.x) + "," + Y(q.y)).join(" "), fill: "none", stroke: "var(--routed)", "stroke-width": 2, "stroke-dasharray": "5 4", opacity: .7 }));
  for (const a of ARMS) {
    const x = X(ov[a].usd), y = Y(100 * ov[a].accuracy);
    svg.append(n("circle", { cx: x, cy: y, r: 7, fill: COLOR[a] }, null), n("text", { x: x + 11, y: y + 4, class: "pt-lbl" }, SHORT[a]));
    svg.lastChild.previousSibling.append(n("title", {}, `${NAME[a]}: ${pct(ov[a].accuracy)} at ${usd(ov[a].usd)}`));
  }
  for (const q of pts) {
    const sel = q.p === S.point, c = n("circle", { cx: X(q.x), cy: Y(q.y), r: sel ? 9 : 5.5, fill: sel ? "var(--routed)" : "var(--panel)", stroke: "var(--routed)", "stroke-width": 2.5, style: "cursor:pointer" });
    c.append(n("title", {}, `${q.p}: ${q.y.toFixed(1)}% at ${usd(q.x)}`));
    c.addEventListener("click", async () => { S.point = q.p; renderDial(); await loadItems(); });
    svg.append(c, n("text", { x: X(q.x), y: Y(q.y) - (sel ? 14 : 10), "text-anchor": "middle", class: sel ? "pt-lbl" : "" }, q.p));
  }
}

/* ---------------------------------------------------------------- per dataset */
function renderTable() {
  const rows = S.curve[S.source][S.point].rows, tb = $("dstable").tBodies[0];
  const poor = Object.fromEntries(S.ov.datasets.map((d) => [d.id, d.judge_poor]));
  const trs = rows.map((r) => {
    const sv = r.cost_saved_pct_vs_opus, tag = S.source === "judge" && poor[r.dataset] ? h("span", { class: "tag", title: "Judge agreement with gold labels is rated POOR on this dataset" }, "judge POOR") : null;
    const tr = h("tr", { class: r.dataset === S.ds ? "sel" : "" },
      h("td", {}, r.label, tag), h("td", {}, r.n),
      h("td", {}, pct(r.accuracy), h("span", { class: "ci" }, pct(r.wilson95[0]) + " – " + pct(r.wilson95[1]))),
      h("td", {}, pct(r.arms.opus.accuracy)), h("td", {}, pct(r.arms.sonnet.accuracy)), h("td", {}, pct(r.arms.luna.accuracy)),
      h("td", { class: sv > 0 ? "pos" : sv < 0 ? "neg" : "" }, sv > 0 ? sv.toFixed(1) + "% saved" : sv < 0 ? Math.abs(sv).toFixed(1) + "% more" : "same"),
      h("td", {}, mixBar(r.mix), h("span", { class: "ci" }, `${r.mix.luna} / ${r.mix.sonnet} / ${r.mix.opus}`)));
    tr.addEventListener("click", async () => { S.ds = r.dataset; $("dssel").value = r.dataset; renderTable(); await loadItems(); $("replay").scrollIntoView(); });
    return tr;
  });
  const P = S.curve[S.source][S.point].pooled, ov = S.ov.pooled_arms;
  trs.push(h("tr", { class: "tot" }, h("td", {}, "All nine (mean)"), h("td", {}, S.ov.n_items),
    h("td", {}, pct(P.accuracy)), h("td", {}, pct(ov.opus.accuracy)), h("td", {}, pct(ov.sonnet.accuracy)), h("td", {}, pct(ov.luna.accuracy)),
    h("td", {}, P.cost_saved_vs_opus_pct.toFixed(1) + "% saved"), h("td", {}, mixBar(P.mix))));
  tb.replaceChildren(...trs);
}

/* ---------------------------------------------------------------- replay */
async function loadItems() {
  stop();
  $("reqcard").replaceChildren(h("div", { class: "small" }, "Loading requests…"));
  try { S.data = await api(`/api/items?ds=${S.ds}&source=${S.source}&point=${S.point}`); }
  catch (e) { $("reqcard").replaceChildren(h("div", { class: "small" }, "Could not load: " + e.message)); return; }
  renderTable(); rebuildSeq();
}
function matches(it, f) {
  const c = it.answers[it.chosen], o = it.answers.opus;
  switch (f) {
    case "luna": case "sonnet": case "opus": return it.chosen === f;
    case "saved": return it.chosen !== "opus" && c.pass && c.usd < o.usd;
    case "miss": return !c.pass && o.pass;
    case "wrong": return !c.pass;
    default: return true;
  }
}
function rebuildSeq() {
  S.seq = S.data.items.filter((it) => matches(it, S.filter)); S.k = 0; renderItem();
}
function step(d) { if (!S.seq.length) return; S.k = Math.max(0, Math.min(S.seq.length - 1, S.k + d)); renderItem(); if (S.k === S.seq.length - 1) stop(); }
function start() { if (!S.seq.length) return; if (S.k >= S.seq.length - 1) S.k = 0, renderItem(); $("play").textContent = "❚❚ Pause"; S.timer = setInterval(() => step(1), +$("speed").value); }
function stop() { if (S.timer) clearInterval(S.timer); S.timer = null; $("play").textContent = "▶ Play"; }
function togglePlay() { S.timer ? stop() : start(); }

function chip(a) { return h("span", { class: "chip " + a }, SHORT[a]); }
function verdict(p) { return h("span", { class: "chip " + (p ? "pass" : "fail") }, p ? "correct" : "wrong"); }

function renderItem() {
  const d = S.data, f = d.dataset;
  const fr = S.ov.datasets.find((x) => x.id === S.ds);
  $("setting").textContent = `${d.label} · ${S.source === "gold" ? "gold-tuned" : "judge-tuned"} rule at ${S.point} (λ = ${lamText(d.lambda)}) · router hash ${fr.router_sha256.slice(0, 12)}… · change the setting in section 3`;
  if (!S.seq.length) {
    $("reqcard").replaceChildren(h("div", { class: "small" }, "No requests match this filter at this setting."));
    $("pipe").replaceChildren(); $("tally").replaceChildren(); return;
  }
  const it = S.seq[S.k], c = it.answers[it.chosen], o = it.answers.opus;
  $("reqcard").replaceChildren(
    h("div", { class: "small" }, `Request ${S.k + 1} of ${S.seq.length}${S.filter !== "all" ? " (filtered)" : ""} · ${it.id} · ${it.subset}`),
    h("pre", { class: "txt" }, it.prompt),
    h("div", { class: "small", style: "margin-top:8px" }, "Reference answer (scoring: " + (it.metric || "n/a") + "): ", h("code", {}, it.reference || "(scored by a program, no single reference)")));

  // step 1: classify
  const s1 = h("div", { class: "step" }, h("div", { class: "num" }, "1"), h("div", {},
    h("h4", {}, "Classify the request"),
    h("p", { class: "why" }, "A small classifier assigns the request to one of the categories the rule was built on. The router never reads the model's answer."),
    h("span", { class: "chip" }, it.category), h("span", { class: "small" }, "  confidence " + (it.confidence == null ? "n/a" : it.confidence.toFixed(2))),
    it.confidence != null ? h("span", { class: "confbar" }, h("i", { style: `width:${100 * it.confidence}%` })) : null));

  // step 2: rule
  let why2;
  if (it.why === "unknown_category") why2 = "This category is not in the frozen policy, so the request goes to the strongest model.";
  else if (it.why === "thin_category") why2 = `Fewer than 5 dev requests fell in this category, so the rule uses the dataset-level choice (${SHORT[d.dataset_level_choice]}).`;
  else why2 = d.lambda == null
    ? "Score = accuracy points gained over Luna on the dev set. Cost is not counted at λ = ∞. Ties go to the cheaper model."
    : `Score = accuracy points gained over Luna on the dev set, minus extra cost converted to points at λ = ${lamText(d.lambda)} per 1,000 answers per point. The highest score wins; ties go to the cheaper model.`;
  const sc = it.scores;
  const s2 = h("div", { class: "step" }, h("div", { class: "num" }, "2"), h("div", {},
    h("h4", {}, "Look up the frozen rule for this category"),
    h("p", { class: "why" }, why2 + (it.category_dev_n != null ? ` (${it.category_dev_n} dev requests in this category.)` : "")),
    sc ? h("div", { class: "scores" }, ...ARMS.map((a) => h("div", { class: it.chosen === a && it.why === "rule" ? "win" : "" }, SHORT[a], h("b", {}, sgn(sc[a], 2)), a === "luna" ? "baseline" : "score"))) : null,
    h("div", { style: "margin-top:8px" }, "Chosen: ", chip(it.chosen))));

  // step 3: answer
  const s3 = h("div", { class: "step" }, h("div", { class: "num" }, "3"), h("div", {},
    h("h4", {}, "Use the recorded answer from " + NAME[it.chosen]),
    h("p", { class: "why" }, `Cost ${usd(c.usd)} · latency ${ms(c.ms)}`),
    h("pre", { class: "txt" }, c.text + (c.cut ? "\n[answer shortened for display]" : "")),
    h("div", { class: "verdict" }, "Scored against the reference: ", verdict(c.pass)),
    liveBlock(it)));

  // step 4: compare
  const dc = 100 * (c.usd - o.usd) / o.usd;
  let line;
  if (it.chosen === "opus") line = "The router sent this one to Opus, so there is no difference from the always-Opus baseline.";
  else if (c.pass && o.pass) line = `Both were correct. Routing saved ${usd(o.usd - c.usd)} on this request (${Math.abs(dc).toFixed(0)}% less).`;
  else if (!c.pass && o.pass) line = `The cheaper model was wrong and Opus was right. This is the price of the saving: ${usd(o.usd - c.usd)} saved, one point of accuracy lost.`;
  else if (c.pass && !o.pass) line = "The cheaper model was right and Opus was wrong on this one. That happens, and it is part of why routing can match Opus.";
  else line = "Both were wrong on this request.";
  const s4 = h("div", { class: "step" }, h("div", { class: "num" }, "4"), h("div", {},
    h("h4", {}, "Compare with always-Opus"),
    h("p", { class: "why" }, line),
    h("div", {}, "Opus: ", verdict(o.pass), ` ${usd(o.usd)} · ${ms(o.ms)}`),
    h("details", {}, h("summary", {}, "Show all three models' answers"),
      h("div", { class: "three" }, ...ARMS.map((a) => { const x = it.answers[a]; return h("div", { class: "card" }, chip(a), " ", verdict(x.pass), h("div", { class: "small" }, `${usd(x.usd)} · ${ms(x.ms)}`), h("pre", { class: "txt" }, x.text)); })))));
  $("pipe").replaceChildren(s1, s2, s3, s4);
  renderTally();
}

function renderTally() {
  const shown = S.seq.slice(0, S.k + 1), n = shown.length;
  let rp = 0, op = 0, ru = 0, ou = 0; const mix = { luna: 0, sonnet: 0, opus: 0 };
  for (const it of shown) { const c = it.answers[it.chosen], o = it.answers.opus; rp += c.pass; op += o.pass; ru += c.usd; ou += o.usd; mix[it.chosen]++; }
  const full = S.filter === "all" && n === S.data.n;
  const row = S.curve[S.source][S.point].rows.find((r) => r.dataset === S.ds);
  const ok = full && Math.abs(rp / n - row.accuracy) < 1e-9 && Math.abs(ru - row.routed_usd) < 1e-9 * Math.max(1, ru);
  const save = ou ? 100 * (ou - ru) / ou : 0;
  $("tally").replaceChildren(
    stat(`Routed accuracy, first ${n}`, pct(rp / n), `Always-Opus ${pct(op / n)}`),
    stat("Answer cost so far", usd(ru), `Always-Opus ${usd(ou)} · ${save >= 0 ? save.toFixed(0) + "% saved" : Math.abs(save).toFixed(0) + "% more"}`),
    h("div", { class: "stat" }, h("div", { class: "k" }, "Where they went"), mixBar(mix, "height:14px;margin:10px 0 6px"), h("div", { class: "s" }, `Luna ${mix.luna} · Sonnet ${mix.sonnet} · Opus ${mix.opus}`)),
    full ? h("div", { class: "callout ok" }, ok ? "✓ All " + n + " requests shown. These totals match the dataset table above exactly." : "All requests shown, but the totals differ from the table. Please report this.") : h("div", { class: "small" }, "Totals cover the requests shown so far. Early totals are noisy: a handful of requests says little."));
}

/* ---------------------------------------------------------------- live mode (paid) */
const money = (x) => "$" + (+x).toFixed(x >= 1 ? 2 : 4);
async function refreshLive() { try { S.live = await api("/api/live/status"); } catch (e) { S.live = { available: false, reason: e.message, armed: false }; } renderPill(); renderLivePanel(); }
function renderPill() {
  const p = $("modepill"), L = S.live || {};
  p.className = "pill" + (S.mode === "live" ? (L.armed ? " armed" : " live") : "");
  p.textContent = S.mode !== "live" ? "RECORDED · $0" : L.armed ? `LIVE · ${money(L.spent)} of ${money(L.cap)} used` : "LIVE · not armed";
  $("modehelp").textContent = S.mode !== "live"
    ? "Replaying answers that Luna, Sonnet and Opus already gave. No AWS account needed and nothing is sent anywhere."
    : "Live calls go to Amazon Bedrock and are billed to your AWS account. Nothing is called until you arm live mode below, and never during autoplay.";
}
function wireLive() {
  $("modeseg").addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    const to = b.dataset.v; if (to === S.mode) return;
    S.mode = to;
    for (const x of $("modeseg").children) x.setAttribute("aria-pressed", x === b);
    if (to === "recorded" && S.live && S.live.armed) { try { S.live = await post("/api/live/disarm"); } catch (err) { /* status is refreshed below */ } }
    await refreshLive(); if (S.seq && S.seq.length) renderItem(); updateCustomButtons();
  });
}
function renderLivePanel() {
  const el = $("livepanel"), L = S.live || {};
  el.classList.toggle("hide", S.mode !== "live");
  if (S.mode !== "live") return;
  if (!L.available) { el.replaceChildren(h("h3", {}, "Live mode is not available"), h("p", { class: "small" }, L.reason || "Unknown reason.")); return; }
  const kids = [h("h3", {}, "Live mode: real calls to Amazon Bedrock"),
    h("p", { class: "small" }, "Each live request uses the same model, request shape and system prompt as the recorded runs, and is billed to the AWS profile below. Real cost comes from the token usage in each response and is appended to the repo's spend ledger. Autoplay never makes calls; only the buttons labelled “live” do."),
    h("div", { class: "kv" }, h("span", {}, "AWS credentials · region"), h("b", {}, `${L.profile === "default-chain" ? "default credential chain" : L.profile} · ${L.region}`)),
    h("div", { class: "kv" }, h("span", {}, "Repo ledger"), h("b", {}, `${money(L.ledger_spent)} spent of ${money(L.ledger_budget)} budget`)),
    h("div", { class: "kv" }, h("span", {}, "Local Decider (for your own requests)"), h("b", {}, L.decider ? "running" : "not running"))];
  if (L.armed) {
    kids.push(h("div", { class: "callout warn" }, `Armed. This session has used ${money(L.spent)} of its ${money(L.cap)} cap over ${L.calls} call${L.calls === 1 ? "" : "s"}. A request that could push past the cap is refused before it is sent.`),
      h("button", { class: "btn danger", onclick: async () => { S.live = await post("/api/live/disarm"); renderPill(); renderLivePanel(); renderItem(); updateCustomButtons(); } }, "Disarm live mode"));
  } else {
    const cap = h("input", { type: "number", min: "0.01", max: String(L.max_cap), step: "0.05", value: "0.50", id: "capin" });
    const ok = h("input", { type: "checkbox", id: "okbox" });
    const msg = h("div", { class: "small", id: "livemsg", style: "margin-top:8px" });
    const say = (t, bad) => { msg.textContent = t; msg.className = bad ? "err" : "small"; };
    const prof = h("input", { type: "text", id: "profsel", list: "proflist", placeholder: "empty = default credential chain", value: L.profile === "default-chain" ? "" : L.profile, autocomplete: "off", spellcheck: "false" });
    const profs = h("datalist", { id: "proflist" }, ...(L.profiles || []).map((p) => h("option", { value: p })));
    const applyProfile = async () => { try { S.live = await post("/api/live/profile", { profile: prof.value }); renderPill(); renderLivePanel(); } catch (e) { say(e.message, true); } };
    prof.addEventListener("change", applyProfile);
    kids.push(h("div", { class: "row" },
      h("div", {}, h("label", { class: "lbl", for: "profsel" }, "AWS profile name"), prof, profs),
      h("div", {}, h("label", { class: "lbl", for: "capin" }, "Session spend cap (USD)"), cap),
      h("button", { class: "btn", onclick: async () => { try { const r = await post("/api/live/check"); say(`Signed in: account ending ${r.account_suffix}, profile ${r.profile}, region ${r.region}.`); } catch (e) { say(e.message, true); } } }, "Check AWS login (free)"),
      h("label", { class: "small", style: "max-width:420px" }, ok, " I understand that live requests call Amazon Bedrock and cost real money, up to this cap."),
      h("button", { class: "btn live", onclick: async () => { try { S.live = await post("/api/live/arm", { cap: parseFloat(cap.value), confirm: ok.checked }); renderPill(); renderLivePanel(); renderItem(); updateCustomButtons(); } catch (e) { say(e.message, true); } } }, "Arm live mode")), msg);
  }
  el.replaceChildren(...kids);
}

function liveBlock(it) {
  const L = S.live || {};
  if (S.mode !== "live") return h("div", { class: "small", style: "margin-top:8px" }, "This is the recorded answer. Switch Data source to Live (top of the page) to run the same request on Bedrock.");
  if (!L.armed) return h("div", { class: "small", style: "margin-top:8px" }, "Live mode is selected but not armed. Arm it in the panel at the top of the page.");
  const key = `${S.ds}|${S.source}|${S.point}|${it.id}`;
  const out = h("div", {}), cmp = h("input", { type: "checkbox" });
  const btn = h("button", { class: "btn live", disabled: "" }, "Run this request live");
  const note = h("span", { class: "small" }, " estimating worst-case cost…");
  const body = (extra) => ({ mode: "item", ds: S.ds, source: S.source, point: S.point, id: it.id, compare_opus: cmp.checked, ...extra });
  const refresh = async () => {
    try {
      const r = await post("/api/live/route", body());
      const arms = it.chosen === "opus" || !cmp.checked ? [it.chosen] : [it.chosen, "opus"];
      const worst = arms.reduce((t, a) => t + (r.worst_usd ? r.worst_usd[a] : 0), 0);
      btn.textContent = `Run this request live (up to ${money(worst)})`; btn.removeAttribute("disabled");
      note.textContent = ` Typical cost is near the recorded ${money(it.answers[it.chosen].usd)}; the worst case assumes a maximum-length answer.`;
    } catch (e) { note.textContent = " " + e.message; note.className = "err"; }
  };
  cmp.addEventListener("change", refresh);
  btn.addEventListener("click", async () => {
    btn.setAttribute("disabled", ""); btn.textContent = "Calling Bedrock…";
    try { const r = await post("/api/live/run", body()); S.liveRes[key] = r; S.live = { ...S.live, ...r.session, armed: true }; renderPill(); renderLivePanel(); showLive(out, r, it); }
    catch (e) { out.replaceChildren(h("div", { class: "err" }, e.message)); }
    btn.textContent = "Run again"; btn.removeAttribute("disabled");
  });
  if (S.liveRes[key]) showLive(out, S.liveRes[key], it);
  refresh();
  return h("div", { style: "margin-top:10px" }, btn, " ", it.chosen === "opus" ? null : h("label", { class: "small" }, cmp, " also run Opus live"), note, out);
}
function showLive(box, r, it) {
  const rec = it.answers[it.chosen];
  box.replaceChildren(...r.results.map((x) => {
    if (x.error) return h("div", { class: "liveres" }, h("h5", {}, "Live · " + NAME[x.arm]), h("div", { class: "err" }, x.error));
    const base = it.answers[x.arm];
    const v = x.scored ? verdict(x.pass) : h("span", { class: "small" }, x.score_note || "not scored");
    return h("div", { class: "liveres" }, h("h5", {}, "Live result · ", chip(x.arm), " ", x.scored ? verdict(x.pass) : null),
      h("table", { class: "cmp" }, h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Recorded"), h("th", {}, "Live"))),
        h("tbody", {}, h("tr", {}, h("td", {}, "Correct"), h("td", {}, verdict(base.pass)), h("td", {}, v)),
          h("tr", {}, h("td", {}, "Cost"), h("td", {}, usd(base.usd)), h("td", {}, usd(x.usd))),
          h("tr", {}, h("td", {}, "Latency"), h("td", {}, ms(base.ms)), h("td", {}, ms(x.ms))),
          h("tr", {}, h("td", {}, "Tokens in / out"), h("td", {}, "n/a"), h("td", {}, `${x.in} / ${x.out}`)))),
      h("pre", { class: "txt" }, x.text + (x.cut ? "\n[answer shortened for display]" : "")),
      x.stop && x.stop !== "end_turn" ? h("div", { class: "err" }, "Stop reason: " + x.stop + " (the answer may be cut off)") : null);
  }), h("div", { class: "small", style: "margin-top:6px" }, `Session: ${money(r.session.spent)} of ${money(r.session.cap)} used over ${r.session.calls} call${r.session.calls === 1 ? "" : "s"}.`));
}

/* ---------------------------------------------------------------- your own request */
function wireCustom() {
  $("cds").replaceChildren(...S.ov.datasets.map((d) => h("option", { value: d.id }, d.label)));
  $("cds").value = S.ds;
  const fillCats = () => {
    const d = S.ov.datasets.find((x) => x.id === $("cds").value);
    $("ccat").replaceChildren(h("option", { value: "" }, "Let the Decider choose (local, free)"), ...d.categories.map((c) => h("option", { value: c }, c)));
  };
  fillCats(); $("cds").addEventListener("change", () => { fillCats(); $("cout").replaceChildren(); updateCustomButtons(); });
  $("croute").addEventListener("click", () => customCall("/api/live/route"));
  $("crun").addEventListener("click", () => customCall("/api/live/run"));
  $("ctext").addEventListener("input", updateCustomButtons);
  updateCustomButtons();
}
function updateCustomButtons() {
  const L = S.live || {}, has = $("ctext").value.trim().length > 0;
  $("croute").disabled = !has;
  $("crun").disabled = !(has && S.mode === "live" && L.armed);
  $("cnote").textContent = S.mode !== "live" ? "Running needs Live mode." : !L.armed ? "Arm live mode at the top of the page to run." : "";
}
async function customCall(path) {
  const out = $("cout"); out.replaceChildren(h("div", { class: "small" }, path.endsWith("run") ? "Calling Bedrock…" : "Routing…"));
  const body = { mode: "custom", ds: $("cds").value, source: S.source, point: S.point, prompt: $("ctext").value, category: $("ccat").value, compare_opus: $("ccmp").checked };
  try {
    const r = await post(path, body);
    if (r.need_category) { out.replaceChildren(h("div", { class: "callout warn" }, r.reason + " Choose a category in the list above and try again.")); return; }
    out.replaceChildren(...customView(r, path.endsWith("run")));
    if (r.session) { S.live = { ...S.live, ...r.session, armed: true }; renderPill(); renderLivePanel(); }
  } catch (e) { out.replaceChildren(h("div", { class: "err" }, e.message)); }
}
function customView(r, ran) {
  const how = { decider: "classified by the local Decider", manual: "category chosen by you" }[r.how];
  const why = r.why === "unknown_category" ? "Category not in the frozen policy, so the strongest model." : r.why === "thin_category" ? `Fewer than 5 dev requests in this category: dataset-level choice.` : "Highest rule score.";
  const cards = [h("div", { class: "step" }, h("div", { class: "num" }, "1"), h("div", {}, h("h4", {}, "Category"), h("p", { class: "why" }, how + (r.confidence != null ? `, confidence ${r.confidence.toFixed(2)}` : "") + "."), h("span", { class: "chip" }, r.category))),
    h("div", { class: "step" }, h("div", { class: "num" }, "2"), h("div", {}, h("h4", {}, "Frozen rule at " + S.point + (r.lambda == null ? " (λ = ∞)" : ` (λ = ${lamText(r.lambda)})`)), h("p", { class: "why" }, why),
      r.scores ? h("div", { class: "scores" }, ...ARMS.map((a) => h("div", { class: r.chosen === a && r.why === "rule" ? "win" : "" }, SHORT[a], h("b", {}, sgn(r.scores[a], 2)), a === "luna" ? "baseline" : "score"))) : null,
      h("div", { style: "margin-top:8px" }, "Chosen: ", chip(r.chosen), r.worst_usd ? h("span", { class: "small" }, `   worst-case cost ${money(r.worst_usd[r.chosen])}${r.chosen !== "opus" ? ` (Opus ${money(r.worst_usd.opus)})` : ""}`) : null)))];
  if (ran) {
    const box = h("div", {}); const fake = { answers: {}, chosen: r.chosen };
    for (const x of r.results) fake.answers[x.arm] = { pass: null, usd: NaN, ms: NaN };
    box.replaceChildren(...r.results.map((x) => x.error ? h("div", { class: "liveres" }, h("h5", {}, "Live · " + NAME[x.arm]), h("div", { class: "err" }, x.error)) :
      h("div", { class: "liveres" }, h("h5", {}, "Live result · ", chip(x.arm)), h("div", { class: "small" }, `Cost ${usd(x.usd)} · latency ${ms(x.ms)} · tokens ${x.in} in / ${x.out} out · not scored (no reference answer)`), h("pre", { class: "txt" }, x.text + (x.cut ? "\n[answer shortened for display]" : "")))),
      h("div", { class: "small" }, `Session: ${money(r.session.spent)} of ${money(r.session.cap)} used.`));
    cards.push(h("div", { class: "step" }, h("div", { class: "num" }, "3"), h("div", {}, h("h4", {}, "Live answer"), box)));
  }
  return cards;
}

boot();
