"use strict";
const ARMS = ["luna", "sonnet", "opus"];
const NAME = { luna: "GPT-6 Luna", sonnet: "Claude Sonnet 5.5", opus: "Claude Opus 5.5" };
const SHORT = { luna: "Luna", sonnet: "Sonnet", opus: "Opus" };
const ROLE = { luna: "Small and cheap. No extended reasoning.", sonnet: "Mid tier. Medium reasoning effort.", opus: "Strongest tested. Medium reasoning effort." };
const COLOR = { luna: "var(--luna)", sonnet: "var(--sonnet)", opus: "var(--opus)", routed: "var(--routed)" };
const POINTS = ["L50", "L60", "L70", "L80", "L86"];

const TOKEN = (document.querySelector("meta[name=demo-token]") || {}).content || "";
const VCOLOR = { static: "var(--c-static)", v1: "var(--c-v1)", v2: "var(--c-v2)", v3: "var(--routed)" };
const RTS = ["static", "v1", "v2", "v3", "v4"];
const VIEWS = ["welcome", "talk", "route", "results", "custom", "compare", "v3plus", "cascade"];
const STEP_OF = { static: "static", v1: "v1", v2: "v2", v3: "v3" };  // router version -> its talk step
const SUBTABS = {  // the tabs a step offers; "talk" is its overview
  router: [["talk", "Overview"], ["route", "Test"], ["results", "Results"], ["custom", "Your own request"]],
  loop: [["talk", "Overview"], ["v3plus", "v3+ simulation"]],
  scoreboard: [["talk", "Overview"], ["compare", "All versions"]],
  cascade: [["talk", "Overview"], ["cascade", "Test"]],
};
const tabsFor = (id) => (STEP_OF[id] ? SUBTABS.router : SUBTABS[id] || null);
const VDESC = {  // deck slide number, one line in the talk's words
  static: ["17", "One model for everything. The replay uses the per-dataset pick (slide 20)."],
  v1: ["25", "Routes on task type: Luna or Opus per type, from 40 dev prompts. Never Sonnet."],
  v2: ["27", "Routes on message classes from dev evaluations: Opus if it beats Luna by a margin."],
  v3: ["29", "Sonnet joins. The cheapest model unless a pricier one is worth λ per point."],
  v4: ["32", "Luna first; a check escalates to Sonnet, then Opus."],
};
const F = { step: 0, timer: null, auto: false, itemId: null, router: null };  // the message walkthrough
const S = { mode: "recorded", deciderPref: "live", keepId: null, live: null, liveRes: {}, ov: null, vers: [], cmp: {}, curve: {}, view: "talk", router: "v3", source: "gold", point: "L50", ds: "banking77", cmpds: "pooled", data: null, seq: [], k: 0, timer: null, filter: "all" };
const ver = (id) => S.vers.find((v) => v.id === id) || { id, label: id, what: "", how: "", scope: "", artefacts: [], available: true };
const isV3 = () => S.router === "v3";
const usedAns = (it) => it.routed_run || it.answers[it.chosen];  // v1: the answer from the recorded routed run
function cur() {
  if (isV3()) { const c = S.cmp[S.source].versions.v3.points[S.point]; return { rows: c.rows, pooled: c.pooled, lambda: c.lambda }; }
  const v = S.cmp[S.source].versions[S.router]; return { rows: v.rows, pooled: v.pooled, lambda: null };
}

const $ = (id) => document.getElementById(id);
const mq = (q) => (window.matchMedia ? window.matchMedia(q) : { matches: false, addEventListener() {} });  // older engines have no matchMedia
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
const usd = (x) => { const neg = x < 0 ? "−" : "", a = Math.abs(x); return neg + (a >= 0.995 ? "$" + a.toFixed(2) : a >= 0.01 ? "$" + a.toFixed(3) : "$" + a.toFixed(5)); };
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
function readHash() {
  const p = new URLSearchParams(location.hash.replace(/^#/, ""));
  const ok = (k, allowed) => (p.has(k) && allowed.includes(p.get(k)) ? p.get(k) : null);
  const dsIds = S.ov.datasets.map((d) => d.id);
  S.view = ok("view", VIEWS) || (ok("tab", ["compare"]) ? "compare" : p.has("step") ? "talk" : "welcome");  // a bare link opens the welcome screen
  S.router = ok("router", RTS.filter((r) => ver(r).available)) || "v3";
  S.source = ok("source", ["gold", "judge"]) || "gold";
  S.point = ok("point", POINTS) || "L50";
  S.ds = ok("ds", dsIds) || "ifeval";  // IFEval: plain writing instructions that read well, and v3 sends them to all three models; Banking77 and CLINC150 wrap their message in a classification task
  S.cmpds = ok("cmpds", ["pooled", ...dsIds]) || "pooled";
  if (!S.hashRead) {  // startup choices from the launcher (routing-demo web): the page opens configured, everything stays changeable
    S.hashRead = true;
    S.mode = ok("mode", ["recorded", "live"]) || "recorded";
    S.deciderPref = ok("decider", ["recorded", "live"]) || "live";
  }
}
function writeHash() {
  const p = new URLSearchParams({ view: S.view, router: S.router });
  if (isV3() || S.view === "compare") p.set("source", S.source);
  if (isV3()) p.set("point", S.point);
  p.set("ds", S.ds);
  if (S.view === "compare") p.set("cmpds", S.cmpds);
  if (S.view === "talk" && T.step) p.set("step", T.step);
  history.replaceState(null, "", "#" + p.toString());
}
async function boot() {
  try {
    [S.ov, S.vers] = await Promise.all([api("/api/overview"), api("/api/versions").then((x) => x.versions)]);
    for (const s of ["gold", "judge"]) { S.cmp[s] = await api("/api/compare?source=" + s); S.curve[s] = S.cmp[s].versions.v3.points; }
  } catch (e) {
    $("tcard").replaceChildren(h("p", { class: "err" }, "Could not load data: " + e.message));
    return;
  }
  readHash();
  renderModels(); renderTicks(); wireControls(); fillDatasetSelect(); wireLive(); wireCustom(); wireFlow(); wireMenu(); wireBoards(); renderVersionSeg(); wireCompare(); wireV3plus(); wireCascade(); loadTalk();
  syncSegs(); applyVersion(); setView(S.view, false);
  for (const x of $("modeseg").children) x.setAttribute("aria-pressed", x.dataset.v === S.mode);
  await refreshLive(); await loadItems();
  window.addEventListener("hashchange", async () => {
    readHash();
    const hs = new URLSearchParams(location.hash.replace(/^#/, "")).get("step");
    if (T.data) { T.step = (hs && T.data.steps.some((s) => s.id === hs)) ? hs : "baseline"; renderTalk(); }
    syncSegs(); applyVersion(); setView(S.view, false); await loadItems();
  });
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
    S.source = b.dataset.v; syncSegs(); writeHash();
    renderDial(); await loadItems();
  });
  $("dialrange").addEventListener("input", async (e) => {
    S.point = POINTS[+e.target.value]; writeHash(); renderDial(); await loadItems();
  });
  $("dssel").addEventListener("change", async (e) => { S.ds = e.target.value; writeHash(); await loadItems(); });
  $("filt").addEventListener("change", (e) => { S.filter = e.target.value; rebuildSeq(); });
  $("next").addEventListener("click", () => step(1));
  $("prev").addEventListener("click", () => step(-1));
  $("play").addEventListener("click", togglePlay);
  $("speed").addEventListener("change", () => { if (S.timer) { stop(); start(); } });
}
function syncSegs() {
  for (const id of ["srcseg", "cmpsrc"]) for (const x of $(id).children) x.setAttribute("aria-pressed", x.dataset.v === S.source);
  $("dssel").value = S.ds; $("cmpds").value = S.cmpds; $("dialrange").value = POINTS.indexOf(S.point);
  for (const x of $("verseg").children) x.setAttribute("aria-checked", String(x.dataset.v === S.router));
}
function fillDatasetSelect() {
  $("dssel").replaceChildren(...S.ov.datasets.map((d) => h("option", { value: d.id }, d.label + " (" + d.n + ")")));
  $("dssel").value = S.ds;
  $("cmpds").replaceChildren(h("option", { value: "pooled" }, "Pooled (mean of nine datasets, 2,697 requests)"), ...S.ov.datasets.map((d) => h("option", { value: d.id }, d.label + " (" + d.n + ")")));
  $("cmpds").value = S.cmpds;
}

/* ---------------------------------------------------------------- tabs and version selector */
function wireMenu() {
  for (const a of document.querySelectorAll('a[data-view="welcome"], #brandlink')) a.addEventListener("click", (e) => { e.preventDefault(); setView("welcome"); });
  $("wstart").addEventListener("click", () => goTalk("baseline"));
  $("wtest").addEventListener("click", () => { T.step = STEP_OF[S.router] || "v3"; setView("route"); });
  const narrow = () => mq("(max-width: 900px)").matches;
  const sync = () => $("menubtn").setAttribute("aria-expanded", String(narrow() ? $("menu").classList.contains("open") : !document.body.classList.contains("menu-collapsed")));
  if (localStorage.getItem("menuCollapsed") === "1") document.body.classList.add("menu-collapsed");
  $("menubtn").addEventListener("click", () => {
    if (narrow()) $("menu").classList.toggle("open");
    else localStorage.setItem("menuCollapsed", document.body.classList.toggle("menu-collapsed") ? "1" : "0");
    sync();
  });
  mq("(max-width: 900px)").addEventListener("change", sync); sync();
}
function setView(v, write = true) {
  if (!VIEWS.includes(v)) v = "talk";
  if (["route", "results", "custom"].includes(v) && !STEP_OF[T.step]) T.step = STEP_OF[S.router] || "v3";
  if (v === "compare") T.step = "scoreboard";
  if (v === "v3plus") T.step = "loop";
  if (v === "cascade") T.step = "cascade";
  const changed = v !== S.view;
  S.view = v; stop(); flowStop(); pStop();
  for (const el of document.querySelectorAll("main .view")) el.classList.toggle("hide", el.dataset.view !== v);
  for (const a of document.querySelectorAll(".menu a")) {
    const on = a.dataset.view ? a.dataset.view === v : v !== "welcome" && a.dataset.step === T.step;
    if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  const tabs = v === "welcome" ? null : tabsFor(T.step), st = $("subtabs");
  st.classList.toggle("hide", !tabs);
  st.replaceChildren(...(tabs || []).map(([id, label]) => h("button", { type: "button", role: "tab", "aria-selected": String(id === v), onclick: () => setView(id) }, label)));
  if ($("menu").classList.contains("open")) { $("menu").classList.remove("open"); $("menubtn").setAttribute("aria-expanded", "false"); }
  if (v === "compare") renderCompare();
  if (v === "cascade") { F.step = 0; if (!K.data || K.ds !== $("kds").value) loadCascade(); else renderCascade(); }
  else if (v === "route") { F.step = 0; renderFlow(); }
  syncDock();
  if (write) writeHash();
  if (changed && write) { window.scrollTo(0, 0); $("main").focus({ preventScroll: true }); }
}
function renderVersionSeg() {
  $("verseg").replaceChildren(...RTS.map((id) => {
    const v = ver(id), [slide, desc] = VDESC[id] || ["", v.what];
    const b = h("button", { type: "button", class: "vopt", role: "radio", "data-v": id, "aria-checked": String(id === S.router), title: v.available ? "" : v.reason },
      h("span", { class: "vname" }, h("span", { class: "sw", style: "--c:" + (VCOLOR[id] || "var(--muted)") }), v.label, h("span", { class: "vslide" }, "slide " + slide)),
      h("span", { class: "vdesc" }, desc), v.available ? null : h("span", { class: "vdesc" }, "Recorded run only: no per-request replay."));
    if (!v.available) b.disabled = true;
    return b;
  }));
  $("verseg").addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b || b.disabled) return;
    await setRouter(b.dataset.v);
  });
  $("verseg").addEventListener("keydown", async (e) => {  // arrow keys move between the selectable versions
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    const opts = [...$("verseg").children].filter((x) => !x.disabled), i = opts.indexOf(document.activeElement);
    const n = opts[(i + (e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : opts.length - 1)) % opts.length];
    n.focus(); await setRouter(n.dataset.v);
  });
  $("vernote").textContent = "";
}
async function setRouter(id) {
  if (id === S.router || !ver(id).available) return;
  S.router = id; syncSegs(); writeHash(); applyVersion(); await loadItems();
}
function applyVersion() {
  const v = ver(S.router);
  $("route-h").textContent = "Test " + v.label;
  $("dialctl").classList.toggle("hide", !isV3());
  $("dialtitle").textContent = isV3() ? "Turn the dial" : "The operating point";
  $("diallede").textContent = isV3() ? "Each position is a frozen routing rule. Moving right spends more to stay closer to Opus. Pick a position and compare the routed result with the baselines."
    : `${v.label} has one frozen operating point, so there is no dial and no gold-or-judge choice. These are its pooled results against the always-on baselines.`;
  $("dstitle").textContent = isV3() ? "Same dial, nine datasets" : `${v.label}, nine datasets`;
  $("routedleg").textContent = isV3() ? "Routed (the five dial positions)" : `${v.label} (one operating point)`;
  $("routedleg").style.setProperty("--c", VCOLOR[S.router]);
  fillCustomCats(); renderDial(); flowStop(); F.step = 0;
}

/* ---------------------------------------------------------------- schema: board drawing and message walkthrough */
const FLOW_TITLE = {
  arrive: "The request arrives at the router", inputs: "The Decider reads the request", output: "The Decider names a category",
  policy: "The frozen rule picks a model for that category", fixed: "The fixed model for this dataset is picked", answer: "The model answers, and the answer is scored",
};
function openBoards(ids, title) {
  const body = $("boardbody");
  body.replaceChildren(...ids.map((b, i) => h("img", { id: i ? null : "boardimg", src: "/board/" + b + ".svg", alt: "Whiteboard drawing " + b + ": the request enters on the left, the models are on the right." })));
  for (const img of body.querySelectorAll("img")) img.onerror = () => img.replaceWith(h("p", { class: "small" }, "This drawing is not available here (board/svg is missing)."));
  $("boardttl").textContent = title;
  $("boardcap").textContent = "The numbered circles are the strokes added at this step of the talk. The dashed row at the bottom is how the version was decided before the held-out test.";
  $("boarddlg").showModal();
}
function wireBoards() {
  $("boardclose").addEventListener("click", () => $("boarddlg").close());
  $("boarddlg").addEventListener("click", (e) => { if (e.target === $("boarddlg")) $("boarddlg").close(); });
}
const flowSteps = () => (S.router === "static" ? ["arrive", "fixed", "answer"] : ["arrive", "defs", "question", "decider", "scores", "output", "policy", "answer"]);
const isCascade = () => S.view === "cascade";
const wSteps = () => (isCascade() ? cSteps(K.data && K.data.items[K.k]) : flowSteps());
const wRender = () => (isCascade() ? renderCascade() : renderFlow());
function syncNext(n) {  // the step button says what its next click does
  const end = F.step >= n - 1, b = $("fnext");
  b.textContent = end ? "Next request ▶" : "Step ▶"; b.setAttribute("aria-label", end ? "Next request" : "Next step");
}
const wReady = () => (isCascade() ? !!(K.data && K.data.items && K.data.items.length) : !!S.seq.length);
function flowStop() { if (F.timer) clearInterval(F.timer); F.timer = null; const b = $("fplay"); if (b) b.textContent = F.step >= wSteps().length - 1 ? "▶ Replay" : "▶ Play"; }
function flowGo(i) { F.step = Math.max(0, Math.min(wSteps().length - 1, i)); F.moved = true; wRender(); }
function flowPlay() {
  flowStop(); if (!wReady()) return;
  if (F.step >= wSteps().length - 1) F.step = 0;
  $("fplay").textContent = "❚❚ Pause";
  F.timer = setInterval(() => { if (F.step >= wSteps().length - 1) { flowStop(); return; } F.step++; F.moved = true; wRender(); }, 3200);
  wRender();
}
function syncDock() {  // the bottom bar belongs to the one-request walkthrough only
  const on = (S.view === "route" && !$("mode-one").classList.contains("hide")) || S.view === "cascade";
  $("dock").classList.toggle("hide", !on); document.body.classList.toggle("has-dock", on);
}
function setRouteMode(mode) {  // "one": a single request step by step; "all": the whole dataset
  const one = mode === "one";
  for (const x of $("routemode").children) x.setAttribute("aria-pressed", String(x.dataset.v === mode));
  $("mode-one").classList.toggle("hide", !one); $("mode-all").classList.toggle("hide", one);
  $("routehint").innerHTML = one
    ? "Pick a request, press <b>Play</b> under What happens, and watch each step: what the router reads, what it decides, which model answers and whether the answer is right."
    : "Press <b>Play</b> to send every held-out request of the dataset through the router, one after the other. The totals add up as it goes; the card below shows the current request.";
  if (one) stop(); else flowStop();
  syncDock();
}
function wireFlow() {
  $("fback").addEventListener("click", () => { flowStop(); flowGo(F.step - 1); });
  $("fnext").addEventListener("click", () => {  // past the last step, the same button moves to the next request
    flowStop();
    if (F.step < wSteps().length - 1) return flowGo(F.step + 1);
    if (isCascade()) { if (K.data && K.data.items && K.k < K.data.items.length - 1) { K.k++; F.step = 0; renderCascade(); } }
    else if (S.k < S.seq.length - 1) { F.step = 0; step(1); }
  });
  $("fplay").addEventListener("click", () => (F.timer ? flowStop() : flowPlay()));
  $("fmsg").addEventListener("click", () => { flowStop(); step(1); });
  $("oneprev").addEventListener("click", () => { flowStop(); step(-1); });
  $("onewrite").addEventListener("click", (e) => { e.preventDefault(); setView("custom"); });
  $("routemode").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) setRouteMode(b.dataset.v); });
}
function clipText(t, n) { return t.length > n ? t.slice(0, n) + "…" : t; }
function policyBody(it, d) {
  if (it.why === "unknown_category") return h("p", { class: "why" }, "This label is not in the frozen policy, so the request goes to the strongest model (Opus).");
  if (S.router === "v1" || S.router === "v2") {
    const pi = it.policy_info, tier = pi && TIER[pi.policy] || (pi && pi.policy);
    return h("div", {}, h("p", { class: "why" }, `The tier map was fixed on dev data. For ${it.category} it says ${tier}.${pi && pi.reason ? " Reason recorded when it was frozen: " + pi.reason + "." : ""}${evidenceLine(pi)}`),
      S.router === "v2" ? h("p", { class: "why" }, "v2 sends a category to Opus only if Opus beat Luna there by more than max(1, 5% of the category) on dev.") : null);
  }
  if (it.why === "thin_category") return h("p", { class: "why" }, `Fewer than 5 dev requests fell in ${it.category}, so the rule uses the dataset-level choice (${SHORT[d.dataset_level_choice]}).`);
  const sc = it.scores;
  return h("div", {}, h("p", { class: "why" }, d.lambda == null
      ? "Score = accuracy points gained over Luna on dev. Cost is not counted at λ = ∞. Ties go to the cheaper model."
      : `Score = accuracy points gained over Luna on dev, minus extra cost converted to points at λ = ${lamText(d.lambda)} per 1,000 answers per point. The highest score wins; ties go to the cheaper model.`),
    sc ? h("div", { class: "scores" }, ...ARMS.map((a) => h("div", { class: it.chosen === a ? "win" : "" }, SHORT[a], h("b", {}, sgn(sc[a], 2)), a === "luna" ? "baseline" : "score"))) : null);
}
/* The request as a person would read it: the customer message or the question, without the dataset's instructions. */
function keyText(p) {
  const m = p.match(/\nMessage: ([\s\S]*?)(\n\n|$)/) || p.match(/Question: ([\s\S]*?)(\n\n(End|Answer)|$)/);
  const t = m ? m[1] : p.replace(/\n\n(End with|Answer with)[\s\S]*$/, "");  // the benchmark's answer-format line is for the model, not the user
  return clipText(t.trim(), 420);
}
const requestKind = (p) => (/\nMessage: /.test(p) ? "The customer's message" : /Question: /.test(p) ? "The question" : "The request");
const TASK = {  // what each benchmark asks the model to do with the request, in plain words
  banking77: "Name the customer's intent: one of 77 banking intents.",
  clinc: "Name the user's intent: one of 150 intents, or out of scope.",
  arc: "Answer the multiple-choice science question with one letter.",
  mmlupro: "Answer the multiple-choice question with one letter.",
  bbh: "Solve the reasoning puzzle and give the final answer.",
  squad: "Answer from the passage, or say it cannot be answered from it.",
  drop: "Read the passage and answer; often a number, a date or a few names.",
  ifeval: "Write the text and follow every instruction in the request.",
  bcb: "Write the Python function the task describes; it is run against unit tests.",
};
const METRIC = {  // how each dataset scores an answer, in plain words; true = compare a final answer with a reference
  intent_exact_match: ["the final intent must equal the reference intent", true],
  exact_match_letter: ["the final letter must equal the reference letter", true],
  exact_match_letter_aj: ["the final letter (A to J) must equal the reference letter", true],
  bbh_exact_match: ["the final answer must equal the reference answer exactly", true],
  "squad_v2_f1>=0.8": ["word overlap (F1) of at least 0.8 with the reference span, or “unanswerable”", true],
  "drop_f1>=0.8": ["word overlap (F1) of at least 0.8 with the reference answer", true],
  ifeval_prompt_strict: ["the official IFEval checker tests every instruction in the prompt", false],
  "bcb_unit_tests_pass@1": ["the code must pass the dataset's unit tests", false],
};
const STAGE = {  // what each step says, and which panels it lights up
  arrive: { on: ["req"], t: () => "The request arrives", d: (it, d) => `A held-out request from ${d.label}. The router gets this text and nothing else.` },
  defs: { on: ["defs", "dec"], t: () => (S.router === "v1" ? "Frozen task types" : "Frozen message classes"), d: (it, d) => S.router === "v1"
    ? `${Object.keys(d.decider.criteria).length} task types for ${d.label}, written from 40 dev prompts before any answer was looked at, and locked with a hash.`
    : `${Object.keys(d.decider.criteria).length} message classes for ${d.label}, derived from 150 dev items and how each model scored on them, and locked with a hash.` },
  question: { on: ["q", "dec"], t: () => "The same question every time", d: () => "The Decider gets the request text, the definitions and this fixed question." },
  decider: { on: ["dec"], t: () => "The Decider runs", d: () => "A small local model compares the text with each definition. It writes no text." },
  scores: { on: ["scores", "dec"], t: () => "It scores every category", d: (it) => it.probs ? "One probability per category, before any model has answered." : "The v1 run recorded only the winning label and its confidence." },
  output: { on: ["out", "dec"], t: () => "It returns one label", d: (it) => `${it.category}, confidence ${it.confidence == null ? "n/a" : it.confidence.toFixed(2)}. The rule uses the label; the confidence is logged only.` },
  policy: { on: ["pol", "model"], t: () => "The frozen rule picks a model", d: (it) => `The rule was fixed on dev data. For ${it.category} it says ${SHORT[it.chosen]}.` },
  fixed: { on: ["pol", "dec", "model"], t: () => "The fixed model for this dataset", d: (it, d) => `Static reads nothing: every ${d.label} request goes to ${SHORT[it.chosen]}.` },
  answer: { on: ["res"], t: () => "The model answers, then the answer is evaluated", d: (it) => { const c = usedAns(it); return `${SHORT[it.chosen]} answered: ${c.pass ? "correct" : "wrong"}, ${usd(c.usd)}.`; } },
};
/* What the Decider (or the static router) is doing at each step, shown inside its box. */
function subSteps(key, it, d) {
  const n = d.decider ? Object.keys(d.decider.criteria).length : 0;
  const order = flowSteps(), here = order.indexOf(key);
  const list = S.router === "static"
    ? [["arrive", "Receive the request"], ["fixed", `Look up the model fixed for ${d.label}`], ["answer", here >= order.indexOf("fixed") ? `Send it to ${SHORT[it.chosen]}` : "Send it to that model"]]
    : [["arrive", "Receive the request text"], ["defs", `Load the ${n} frozen definitions`], ["question", "Ask the fixed question"],
       ["decider", "Compare the text with each definition"], ["scores", "Score every category"], ["output", here >= order.indexOf("output") ? `Return the top label: ${it.category}` : "Return the top label"]];
  const done = here >= order.indexOf("policy") && S.router !== "static";
  const lis = list.map(([k, txt]) => {
    const i = order.indexOf(k), state = done || i < here ? "done" : i === here ? "cur" : "todo";
    return h("li", { class: state }, h("span", { class: "mk", "aria-hidden": "true" }, state === "done" ? "✓" : state === "cur" ? "▶" : "·"), txt);
  });
  if (done) lis.push(h("li", { class: "cur" }, h("span", { class: "mk", "aria-hidden": "true" }, "→"), "Label handed to the rule"));
  return h("ol", { class: "substeps" }, ...lis);
}
/* The request as a record that fills in as it moves through the router. */
function reqState(key, it) {
  const order = flowSteps(), at = (k) => order.indexOf(k) >= 0 && order.indexOf(key) >= order.indexOf(k), stat = S.router === "static";
  const status = stat ? { arrive: "received", fixed: "routed", answer: "answered and scored" }[key]
    : { arrive: "received", defs: "classifying", question: "classifying", decider: "classifying", scores: "classifying", output: "classified", policy: "routed", answer: "answered and scored" }[key];
  const c = usedAns(it);
  const fields = [
    ["Status", status, false],
    ...(stat ? [] : [[S.router === "v1" ? "Task type" : "Class", at("output") ? it.category + (it.confidence == null ? "" : ` (${it.confidence.toFixed(2)})`) : null, key === "output"]]),
    ["Model", at(stat ? "fixed" : "policy") ? SHORT[it.chosen] : null, key === (stat ? "fixed" : "policy")],
    ["Verdict", at("answer") ? (c.pass ? "correct" : "wrong") : null, key === "answer", at("answer") ? (c.pass ? "pass" : "fail") : ""],
    ["Cost", at("answer") ? usd(c.usd) : null, key === "answer"],
  ];
  return h("dl", { class: "reqstate", "aria-label": "State of the request" }, ...fields.map(([k, v, hot, tone]) =>
    h("div", { class: "rs" + (v == null ? " pending" : "") + (hot && v != null ? " hot" : "") + (tone ? " " + tone : "") }, h("dt", {}, k), h("dd", {}, v == null ? "—" : v))));
}
function renderFlow() {
  const box = $("flow"), d = S.data;
  const empty = (msg) => {  // the bottom bar must not keep the previous request's step and state
    box.replaceChildren(h("p", { class: "small" }, msg));
    $("dockcap").replaceChildren(h("span", { class: "dockline" }, msg)); $("dockstate").replaceChildren();
  };
  if (!d || d.router !== S.router) { empty("Loading…"); return; }
  if (!S.seq.length) { empty("No request matches this filter."); $("fpos").textContent = ""; $("onetext").textContent = ""; return; }
  const it = S.seq[S.k], steps = flowSteps();
  const changed = F.itemId !== it.id || F.router !== S.router;
  F.itemId = it.id; F.router = S.router;
  $("onemeta").textContent = `A held-out request from ${d.label} (${it.id}), sent through ${ver(S.router).label}.`;
  $("onetext").textContent = keyText(it.prompt); $("onelabel").textContent = requestKind(it.prompt);
  $("fpos").textContent = `${S.k + 1} of ${S.seq.length}`;
  if (F.auto) { F.auto = false; F.step = 0; flowPlay(); return; }
  if (changed && !F.timer) F.step = 0;
  F.step = Math.min(F.step, steps.length - 1);
  const key = steps[F.step], st = STAGE[key];
  const seen = new Set(steps.slice(0, F.step).flatMap((k) => STAGE[k].on)), cur = new Set(st.on);
  const OUTCOME = new Set(["scores", "out", "pol", "model", "res"]);  // panels that would give the result away before their step
  const panel = (id, title, ...kids) => {
    const state = cur.has(id) ? "cur" : seen.has(id) ? "done" : "todo";
    if (state === "todo" && OUTCOME.has(id)) kids = [h("p", { class: "small pending-note" }, "Not reached yet.")];
    return h("div", { class: "sp " + state, "data-p": id }, title ? h("h5", {}, title) : null, ...kids);
  };
  const dc = d.decider, c = usedAns(it), o = it.answers.opus, isStatic = S.router === "static";
  const dots = h("span", { class: "dots", "aria-hidden": "true" }, ...steps.map((_, i) => h("span", { class: i < F.step ? "done" : i === F.step ? "cur" : "" })));
  // bottom bar: where we are, what happens now, and the request's state, always on screen
  $("dockcap").replaceChildren(h("span", { class: "eyebrow" }, `Step ${F.step + 1} of ${steps.length}`), dots, h("span", { class: "dockline" }, h("b", {}, st.t(it, d) + ". "), st.d(it, d)));
  $("dockstate").replaceChildren(reqState(key, it));
  // four stages in a row: Request → Router → Model → Answer
  const stageOn = (ids) => ids.some((x) => cur.has(x)) ? "cur" : ids.some((x) => seen.has(x)) ? "done" : "todo";
  const stage = (cls, title, ids, ...kids) => h("section", { class: "stg " + cls + " " + stageOn(ids), "aria-label": title }, h("h4", {}, title), ...kids);
  const arrow = () => h("div", { class: "stg-arrow", "aria-hidden": "true" }, "→");
  const reqStage = stage("s-req", "Request", ["req"],
    panel("req", requestKind(it.prompt), h("p", { class: "quote" }, "“" + keyText(it.prompt) + "”")));
  const pol = d.policy && typeof d.policy === "object" ? Object.entries(d.policy) : [];
  let router;
  if (isStatic) {
    router = stage("s-router", "Router · Static", ["dec", "pol"],
      panel("dec", "", h("div", { class: "decbox" }, h("b", {}, "Static"), h("span", {}, "no Decider, no category")), subSteps(key, it, d)),
      panel("pol", "Fixed mapping (set on dev)", h("p", {}, `${d.label} → `, chip(it.chosen)), h("p", { class: "small" }, d.version_info.rule || "")));
  } else {
    const picked = seen.has("out") || cur.has("out");  // once the label is out, its definition opens in full; the others stay at two lines
    const defs = Object.entries(dc.criteria).map(([k, v]) => h("div", { class: "def" + (picked && k === it.category ? " hit" : " clamp") }, h("code", {}, k), " ", h("span", {}, v)));
    const probs = it.probs ? Object.entries(it.probs).sort((a, b) => b[1] - a[1]).map(([k, v]) => h("div", { class: "pbar" + (k === it.category ? " top" : "") }, h("code", {}, k), h("span", { class: "t" }, h("i", { style: "width:" + Math.round(v * 100) + "%" })), h("b", {}, v.toFixed(2))))
      : [h("p", { class: "small" }, "Not recorded for v1: only the label and its confidence.")];
    router = stage("s-router", "Router · " + ver(S.router).label, ["defs", "q", "dec", "scores", "out", "pol"],
      h("div", { class: "rgrid" },
        h("div", { class: "col" },
          panel("defs", S.router === "v1" ? "Task types (frozen, from dev prompts)" : "Message classes (frozen, from dev evaluations)", ...defs, h("p", { class: "small" }, dc.file + (dc.criteria_sha256 ? " · sha256 " + dc.criteria_sha256.slice(0, 12) + "…" : "")))),
        h("div", { class: "col" },
          panel("dec", "", h("div", { class: "decbox" }, h("b", {}, "Decider"), h("span", {}, "small local model · writes no text")), subSteps(key, it, d),
            h("p", { class: "small" }, "It never sees the dataset name, the reference answer or any model's answer. In the recorded run it read the full benchmark prompt (shown in the Model step).")))),
      // what the Decider is asked, what it scores and what it returns: full width, one under the other
      panel("q", "Question", h("code", {}, dc.question || "")),
      panel("scores", "Scores", ...probs),
      panel("out", "Output", h("p", {}, h("span", { class: "chip" }, it.category), " ", h("span", { class: "chip" }, "conf " + (it.confidence == null ? "n/a" : it.confidence.toFixed(2)))), h("p", { class: "small" }, "Routing uses the label. Confidence is logged only.")),
      panel("pol", S.router === "v1" ? "Task routing policy table (fixed on dev)" : "Content routing policy table (fixed on dev)", h("table", { class: "cmp poltab" }, h("tbody", {}, ...pol.map(([k, m]) => h("tr", { class: k === it.category ? "sel" : "" }, h("td", {}, h("code", {}, k)), h("td", {}, chip(m)))))),
        h("details", { class: "why-model" }, h("summary", {}, "Why this model"), policyBody(it, d))));
  }
  const modelStage = stage("s-model", "Model", ["model"],
    panel("model", "Chosen", h("p", { class: "bigchip" }, chip(it.chosen)), h("p", { class: "small" }, NAME[it.chosen] + ". " + ROLE[it.chosen]),
      h("p", { class: "small" }, isStatic ? `Fixed for ${d.label}.` : `Picked by the rule for ${it.category}.`),
      h("h6", {}, "What the benchmark asks the model"), h("p", {}, TASK[S.ds] || "Answer the request."),
      h("h6", {}, "Full prompt as sent"), h("pre", { class: "txt short" }, it.prompt)));
  const metric = METRIC[it.metric] || [it.metric || "scored against the reference", true];
  const fin = (c.text || "").match(/Final answer:\s*(.+)\s*$/i);
  const evalRows = [
    metric[1] ? ["Final answer", fin ? h("code", {}, fin[1].trim()) : h("span", { class: "small" }, "no “Final answer” line")] : null,
    metric[1] && it.reference ? ["Reference", h("code", {}, clipText(String(it.reference), 160))] : null,
    ["Checked by", metric[0]],
    ["Verdict", verdict(c.pass)],
  ].filter(Boolean);
  const answerStage = stage("s-answer", "Answer", ["res"],
    panel("res", seen.has("res") || cur.has("res") ? `${SHORT[it.chosen]}'s answer` : "The model's answer",
      c.text ? h("pre", { class: "txt answer" }, c.text) : h("p", { class: "small" }, "No answer text recorded."),
      h("h6", {}, "Evaluation"),
      h("dl", { class: "evalrows" }, ...evalRows.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)])),
      h("h6", {}, "Cost and time"),
      h("p", { class: "small" }, `${usd(c.usd)} · ${ms(c.ms)}` + (it.chosen === "opus" ? " · same as always-Opus" : ` · always-Opus: ${usd(o.usd)}, ${o.pass ? "correct" : "wrong"}`))));
  const grid = h("div", { class: "pipeline" }, reqStage, arrow(), router, arrow(), modelStage, arrow(), answerStage);
  box.replaceChildren(grid);
  if (F.moved) {  // bring the lit panel into view when it is off screen; never on first render
    F.moved = false;
    const el = [...grid.querySelectorAll(".sp.cur")].find((x) => x.dataset.p !== "dec") || grid.querySelector(".sp.cur");
    if (el) { const r = el.getBoundingClientRect(); if (r.top < 120 || r.bottom > innerHeight - 130) el.scrollIntoView({ block: "nearest", behavior: mq("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); }
  }
  if (!F.timer) $("fplay").textContent = F.step >= steps.length - 1 ? "▶ Replay" : "▶ Play";
  syncNext(steps.length);
}

/* ---------------------------------------------------------------- the cascade, request by request (recorded run) */
const K = { data: null, k: 0, ds: null };
const TIER_NAME = { luna: "Luna", sonnet: "Sonnet", opus: "Opus" };
function cSteps(it) {  // arrive, then each tier's answer and its check, then the evaluation
  if (!it) return ["arrive"];
  const out = ["arrive"];
  it.steps.forEach((st, i) => { out.push("a" + i); if (st.check || st.reason === "structural" || (st.structural && !st.structural.ok)) out.push("c" + i); });
  return [...out, "eval"];
}
function checkWord(st, nextArm) {
  if (st.reason === "released") return "at or above τ: the answer is released";
  if (st.reason === "below_threshold") return `below τ: escalate to ${TIER_NAME[nextArm] || "the next tier"}`;
  if (st.structural && (st.structural.empty || st.structural.truncated)) return `${st.structural.empty ? "empty" : "cut off"} answer: escalate without a check`;
  return st.reason || "";
}
async function loadCascade() {
  const ds = $("kds").value || S.ds; K.ds = ds; K.data = null; K.k = 0; F.step = 0;
  $("kflow").replaceChildren(h("p", { class: "small" }, "Loading the recorded cascade run…"));
  try { const d = await api("/api/cascade?ds=" + ds); if (K.ds !== ds) return; K.data = d; }
  catch (e) { K.data = { available: false, reason: e.message }; }
  renderCascade();
}
function wireCascade() {
  $("kds").replaceChildren(...S.ov.datasets.map((x) => h("option", { value: x.id }, x.label + " (" + x.n + ")")));
  $("kds").value = S.ds;
  $("kds").addEventListener("change", () => { flowStop(); loadCascade(); });
  $("kprev").addEventListener("click", () => { if (!K.data || !K.data.items) return; flowStop(); K.k = Math.max(0, K.k - 1); F.step = 0; renderCascade(); });
  $("knext").addEventListener("click", () => { if (!K.data || !K.data.items) return; flowStop(); K.k = Math.min(K.data.items.length - 1, K.k + 1); F.step = 0; renderCascade(); });
}
function renderCascade() {
  const box = $("kflow"), d = K.data;
  const empty = (msg) => { box.replaceChildren(h("p", { class: "small" }, msg)); $("dockcap").replaceChildren(h("span", { class: "dockline" }, msg)); $("dockstate").replaceChildren(); };
  if (!d) return empty("Loading…");
  if (!d.available || !d.items.length) return empty(d.reason || "No recorded request for this dataset.");
  const it = d.items[K.k], steps = cSteps(it);
  F.step = Math.min(F.step, steps.length - 1);
  const key = steps[F.step], at = (k) => steps.indexOf(k) >= 0 && steps.indexOf(k) <= F.step;
  $("kmeta").textContent = `A held-out request from ${d.label} (${it.id}), sent through the cascade.`;
  $("ktext").textContent = keyText(it.prompt); $("klabel").textContent = requestKind(it.prompt);
  $("kpos").textContent = `${K.k + 1} of ${d.items.length}`;
  const last = it.steps.length - 1, fin = it.steps[last] || {};
  const reachedArms = it.steps.map((s) => s.arm);
  // caption for the current step
  let title = "", line = "";
  if (key === "arrive") { title = "The request arrives"; line = "Luna, the cheapest model, answers first. A checker from another model family decides whether to release it."; }
  else if (key === "eval") { title = "The released answer is evaluated"; line = `${TIER_NAME[it.final]}'s answer: ${it.pass ? "correct" : "wrong"}. Total ${usd(it.total_usd)}, of which checks ${usd(it.check_usd)}.`; }
  else {
    const i = +key.slice(1), st = it.steps[i];
    if (key[0] === "a") { title = `${TIER_NAME[st.arm]} answers`; line = `${usd(st.usd)} · ${ms(st.ms)}.` + (st.reason === "last_tier" ? " Opus is the last tier: its answer is released without a check." : ""); }
    else { title = `The check scores ${TIER_NAME[st.arm]}'s answer`; line = st.check ? `${st.check.model} says ${st.check.verdict}, confidence ${(+st.check.confidence).toFixed(2)} against τ = ${st.threshold}: ${checkWord(st, it.steps[i + 1] && it.steps[i + 1].arm)}.` : checkWord(st, it.steps[i + 1] && it.steps[i + 1].arm) + "."; }
  }
  const dots = h("span", { class: "dots", "aria-hidden": "true" }, ...steps.map((_, i) => h("span", { class: i < F.step ? "done" : i === F.step ? "cur" : "" })));
  $("dockcap").replaceChildren(h("span", { class: "eyebrow" }, `Step ${F.step + 1} of ${steps.length}`), dots, h("span", { class: "dockline" }, h("b", {}, title + ". "), line));
  // request state
  let tier = null, conf = null, spent = 0, status = "received";
  it.steps.forEach((st, i) => {
    if (at("a" + i)) { tier = st.arm; spent += st.usd || 0; status = `${TIER_NAME[st.arm]} answered`; }
    if (at("c" + i)) { spent += (st.check && st.check.usd) || 0; if (st.check) conf = `${(+st.check.confidence).toFixed(2)} vs τ ${st.threshold}`; status = st.reason === "released" ? `released at ${TIER_NAME[st.arm]}` : `escalated from ${TIER_NAME[st.arm]}`; }
  });
  if (key === "eval") { status = "answered and scored"; spent = it.total_usd; }
  const hot = key[0] === "c" ? "Check" : key[0] === "a" ? "Tier" : key === "eval" ? "Verdict" : "";
  const fields = [["Status", status], ["Tier", tier ? TIER_NAME[tier] : null], ["Check", conf], ["Verdict", key === "eval" ? (it.pass ? "correct" : "wrong") : null, key === "eval" ? (it.pass ? "pass" : "fail") : ""], ["Cost so far", F.step ? usd(spent) : null]];
  $("dockstate").replaceChildren(h("dl", { class: "reqstate", "aria-label": "State of the request" }, ...fields.map(([k, v, tone]) =>
    h("div", { class: "rs" + (v == null ? " pending" : "") + (k === hot && v != null ? " hot" : "") + (tone ? " " + tone : "") }, h("dt", {}, k), h("dd", {}, v == null ? "—" : v)))));
  // the stages: Request → Luna → Sonnet → Opus → Answer
  const sstate = (keys) => keys.includes(key) ? "cur" : keys.some(at) ? "done" : "todo";
  const sp = (state, title, ...kids) => h("div", { class: "sp " + state }, title ? h("h5", {}, title) : null, ...(state === "todo" ? [h("p", { class: "small pending-note" }, "Not reached yet.")] : kids));
  const tierStage = (arm) => {
    const i = reachedArms.indexOf(arm);
    if (i < 0) {  // this tier was never called for this request
      const done = at("eval") || (F.step > 0 && steps.slice(0, F.step + 1).some((k) => k[0] === "c" && it.steps[+k.slice(1)].reason === "released"));
      return h("section", { class: "stg todo", "aria-label": TIER_NAME[arm] }, h("h4", {}, TIER_NAME[arm]), h("div", { class: "sp todo" }, h("p", { class: "small pending-note" }, done ? `Not needed: the answer was released at ${TIER_NAME[fin.arm]}.` : "Not reached yet.")));
    }
    const st = it.steps[i], aState = sstate(["a" + i]), hasCheck = steps.includes("c" + i), cState = sstate(["c" + i]);
    const stageState = [aState, cState].includes("cur") ? "cur" : aState === "todo" ? "todo" : "done";
    return h("section", { class: "stg " + stageState, "aria-label": TIER_NAME[arm] }, h("h4", {}, TIER_NAME[arm], " ", h("span", { class: "small" }, NAME[arm])),
      sp(aState, "Answer", st.text ? h("pre", { class: "txt short" }, st.text) : h("p", { class: "small" }, "No text."), h("p", { class: "small" }, `${usd(st.usd)} · ${ms(st.ms)}`)),
      hasCheck ? sp(cState, "Check", st.check ? h("div", {}, h("p", {}, `${st.check.model}: `, h("b", {}, st.check.verdict), ` · confidence ${(+st.check.confidence).toFixed(2)}`),
          h("div", { class: "tau" }, h("span", { class: "t" }, h("i", { style: "width:" + Math.round(100 * st.check.confidence) + "%" }), h("b", { class: "mark", style: "left:" + Math.round(100 * st.threshold) + "%" })), h("span", { class: "small" }, `τ ${st.threshold}`))) : null,
        h("p", { class: "decision " + (st.reason === "released" ? "rel" : "esc") }, checkWord(st, it.steps[i + 1] && it.steps[i + 1].arm))) : (st.reason === "last_tier" ? sp(aState, "Check", h("p", { class: "small" }, "Last tier: released without a check.")) : null));
  };
  const finText = (fin.text || "").match(/Final answer:\s*(.+)\s*$/i);
  const metric = METRIC[it.metric] || [it.metric || "scored against the reference", true];
  const evalRows = [metric[1] ? ["Final answer", finText ? h("code", {}, finText[1].trim()) : h("span", { class: "small" }, "no “Final answer” line")] : null,
    metric[1] && it.reference ? ["Reference", h("code", {}, clipText(String(it.reference), 160))] : null, ["Checked by", metric[0]], ["Verdict", verdict(it.pass)]].filter(Boolean);
  const evalState = sstate(["eval"]);
  const answerStage = h("section", { class: "stg " + evalState, "aria-label": "Answer" }, h("h4", {}, "Answer"),
    sp(evalState, at("eval") ? `${TIER_NAME[it.final]}'s answer, released` : "The released answer", h("h6", {}, "Evaluation"),
      h("dl", { class: "evalrows" }, ...evalRows.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)])),
      h("h6", {}, "Cost and time"), h("p", { class: "small" }, `${usd(it.total_usd)} in all: answers ${usd(it.answers_usd)}, checks ${usd(it.check_usd)} · ${ms(it.ms)}`)));
  const reqState2 = sstate(["arrive"]);
  const reqStage = h("section", { class: "stg " + reqState2, "aria-label": "Request" }, h("h4", {}, "Request"),
    h("div", { class: "sp " + reqState2 }, h("h5", {}, requestKind(it.prompt)), h("p", { class: "quote" }, "“" + keyText(it.prompt) + "”")));
  const arrow = () => h("div", { class: "stg-arrow", "aria-hidden": "true" }, "→");
  const grid = h("div", { class: "pipeline pipeline5" }, reqStage, arrow(), tierStage("luna"), arrow(), tierStage("sonnet"), arrow(), tierStage("opus"), arrow(), answerStage);
  box.replaceChildren(grid);
  if (F.moved) { F.moved = false; const el = grid.querySelector(".sp.cur"); if (el) { const r = el.getBoundingClientRect(); if (r.top < 120 || r.bottom > innerHeight - 130) el.scrollIntoView({ block: "nearest", behavior: mq("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); } }
  if (!F.timer) $("fplay").textContent = F.step >= steps.length - 1 ? "▶ Replay" : "▶ Play";
  syncNext(steps.length);
}

/* ---------------------------------------------------------------- dial */
function lamExplain(p, lam) {
  if (lam == null) return "λ = ∞. Cost no longer counts against a model: for each category the rule picks whichever model gained most accuracy on the dev set, and the cheaper one on ties.";
  return `λ = ${lamText(lam)}. A model is worth its extra cost only if it buys one accuracy point for no more than ${lamText(lam)} per 1,000 answers. Lower λ is stricter about cost.`;
}
function staticNote() {
  const pol = S.cmp[S.source].versions.static.policy;
  return "Static picks one fixed model per dataset: " + S.ov.datasets.map((d) => `${d.label} ${SHORT[pol[d.id]]}`).join(", ") + ". Rule: " + S.cmp[S.source].versions.static.rule + ".";
}
function renderDial() {
  const c = cur(), P = c.pooled, ov = S.ov.pooled_arms, v = ver(S.router);
  const i = POINTS.indexOf(S.point);
  $("dialrange").value = i;
  for (const t of $("ticks").children) t.classList.toggle("on", +t.dataset.i === i);
  if (isV3()) {
    const cv = S.curve[S.source];
    const same = i > 0 && JSON.stringify(cv[POINTS[i - 1]].pooled.mix) === JSON.stringify(P.mix) && cv[POINTS[i - 1]].pooled.usd === P.usd;
    $("dialnote").textContent = lamExplain(S.point, c.lambda) + (same ? " This is the same policy as " + POINTS[i - 1] + ": nothing more is worth buying." : "");
  } else {
    $("dialnote").textContent = S.router === "static" ? staticNote()
      : "Per predicted category, a frozen policy sends the request to Luna or to Opus, from the dev pass counts of both. A category outside the policy goes to Opus." + (S.router === "v1" ? " The held-out answers are those of the recorded v1 routed run." : "");
  }
  $("judgewarn").classList.toggle("hide", !(isV3() && S.source === "judge"));
  const tag = isV3() ? S.point : v.label;

  const dOpus = P.points_below_opus, cOpus = P.cost_saved_vs_opus_pct;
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
    `${isV3() ? "At " + tag : tag} the router gives up ${Math.abs(dOpus).toFixed(1)} accuracy point${Math.abs(dOpus) === 1 ? "" : "s"} against always-Opus and removes ${cOpus.toFixed(1)}% of its answer bill. ` +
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
  const pts = isV3() ? POINTS.map((p) => ({ p, x: cv[p].pooled.usd, y: 100 * cv[p].pooled.accuracy }))
    : [{ p: ver(S.router).label, x: cur().pooled.usd, y: 100 * cur().pooled.accuracy }];
  const col = VCOLOR[S.router];
  const xs = [...ARMS.map((a) => ov[a].usd), ...pts.map((q) => q.x)], ys = [...ARMS.map((a) => 100 * ov[a].accuracy), ...pts.map((q) => q.y)];
  const xmax = Math.ceil(Math.max(...xs) / 5) * 5, ymin = Math.floor(Math.min(...ys) / 5) * 5 - 0, ymax = Math.ceil(Math.max(...ys) / 5) * 5;
  const X = (v) => m.l + (v / xmax) * (W - m.l - m.r), Y = (v) => H - m.b - ((v - ymin) / (ymax - ymin)) * (H - m.t - m.b);
  const n = (t, a, txt) => { const e = document.createElementNS("http://www.w3.org/2000/svg", t); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); if (txt != null) e.textContent = txt; return e; };
  svg.replaceChildren();
  for (let v = ymin; v <= ymax; v += 5) { svg.append(n("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: "axis" }), n("text", { x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, v + "%")); }
  for (let v = 0; v <= xmax; v += 5) svg.append(n("text", { x: X(v), y: H - m.b + 18, "text-anchor": "middle" }, "$" + v));
  svg.append(n("text", { x: (W + m.l) / 2, y: H - 6, "text-anchor": "middle" }, "Answer cost for all 2,697 requests (USD)"),
    n("text", { x: 14, y: (H - m.b) / 2, "text-anchor": "middle", transform: `rotate(-90 14 ${(H - m.b) / 2})` }, "Mean accuracy over 9 datasets"));
  svg.append(n("polyline", { points: pts.map((q) => X(q.x) + "," + Y(q.y)).join(" "), fill: "none", stroke: col, "stroke-width": 2, "stroke-dasharray": "5 4", opacity: .7 }));
  for (const a of ARMS) {
    const x = X(ov[a].usd), y = Y(100 * ov[a].accuracy);
    svg.append(n("circle", { cx: x, cy: y, r: 7, fill: COLOR[a] }, null), n("text", { x: x + 11, y: y + 4, class: "pt-lbl" }, SHORT[a]));
    svg.lastChild.previousSibling.append(n("title", {}, `${NAME[a]}: ${pct(ov[a].accuracy)} at ${usd(ov[a].usd)}`));
  }
  for (const q of pts) {
    const sel = !isV3() || q.p === S.point, c = n("circle", { cx: X(q.x), cy: Y(q.y), r: sel ? 9 : 5.5, fill: sel ? col : "var(--panel)", stroke: col, "stroke-width": 2.5, style: isV3() ? "cursor:pointer" : "" });
    c.append(n("title", {}, `${q.p}: ${q.y.toFixed(1)}% at ${usd(q.x)}`));
    if (isV3()) c.addEventListener("click", async () => { S.point = q.p; writeHash(); renderDial(); await loadItems(); });
    svg.append(c, n("text", { x: X(q.x), y: Y(q.y) - (sel ? 14 : 10), "text-anchor": "middle", class: sel ? "pt-lbl" : "" }, q.p));
  }
}

/* ---------------------------------------------------------------- per dataset */
function renderTable() {
  const rows = cur().rows, tb = $("dstable").tBodies[0];
  const poor = Object.fromEntries(S.ov.datasets.map((d) => [d.id, d.judge_poor]));
  const trs = rows.map((r) => {
    const sv = r.cost_saved_pct_vs_opus, tag = isV3() && S.source === "judge" && poor[r.dataset] ? h("span", { class: "tag", title: "Judge agreement with gold labels is rated POOR on this dataset" }, "judge POOR") : null;
    const tr = h("tr", { class: r.dataset === S.ds ? "sel" : "" },
      h("td", {}, r.label, tag), h("td", {}, r.n),
      h("td", {}, pct(r.accuracy), h("span", { class: "ci" }, pct(r.wilson95[0]) + " – " + pct(r.wilson95[1]))),
      h("td", {}, pct(r.arms.opus.accuracy)), h("td", {}, pct(r.arms.sonnet.accuracy)), h("td", {}, pct(r.arms.luna.accuracy)),
      h("td", { class: sv > 0 ? "pos" : sv < 0 ? "neg" : "" }, sv > 0 ? sv.toFixed(1) + "% saved" : sv < 0 ? Math.abs(sv).toFixed(1) + "% more" : "same"),
      h("td", {}, mixBar(r.mix), h("span", { class: "ci" }, `${r.mix.luna} / ${r.mix.sonnet} / ${r.mix.opus}`)));
    tr.addEventListener("click", async () => { S.ds = r.dataset; $("dssel").value = r.dataset; writeHash(); renderTable(); await loadItems(); setView("route"); setRouteMode("all"); requestAnimationFrame(() => $("replay").scrollIntoView()); });
    return tr;
  });
  const P = cur().pooled, ov = S.ov.pooled_arms;
  trs.push(h("tr", { class: "tot" }, h("td", {}, "All nine (mean)"), h("td", {}, S.ov.n_items),
    h("td", {}, pct(P.accuracy)), h("td", {}, pct(ov.opus.accuracy)), h("td", {}, pct(ov.sonnet.accuracy)), h("td", {}, pct(ov.luna.accuracy)),
    h("td", {}, P.cost_saved_vs_opus_pct.toFixed(1) + "% saved"), h("td", {}, mixBar(P.mix))));
  tb.replaceChildren(...trs);
}

/* ---------------------------------------------------------------- replay */
const curQuery = () => `/api/items?ds=${S.ds}&router=${S.router}` + (isV3() ? `&source=${S.source}&point=${S.point}` : "");
async function loadItems() {
  stop(); if (P.key !== pQuery()) pLoad();
  $("reqcard").replaceChildren(h("div", { class: "small" }, "Loading requests…"));
  const q = curQuery();
  let data;
  try { data = await api(q); }
  catch (e) { $("reqcard").replaceChildren(h("div", { class: "small" }, "Could not load: " + e.message)); return; }
  if (q !== curQuery()) return;  // a newer selection replaced this request
  S.data = data;
  renderTable(); rebuildSeq();
}
function matches(it, f) {
  const c = usedAns(it), o = it.answers.opus;
  switch (f) {
    case "luna": case "sonnet": case "opus": return it.chosen === f;
    case "saved": return it.chosen !== "opus" && c.pass && c.usd < o.usd;
    case "miss": return !c.pass && o.pass;
    case "wrong": return !c.pass;
    default: return true;
  }
}
function rebuildSeq() {
  S.seq = S.data.items.filter((it) => matches(it, S.filter)); S.k = 0;
  if (S.keepId) { S.k = Math.max(0, S.seq.findIndex((it) => it.id === S.keepId)); S.keepId = null; }  // a version or parameter change keeps the same request
  renderItem();
}
function step(d) { if (!S.seq.length) return; S.k = Math.max(0, Math.min(S.seq.length - 1, S.k + d)); renderItem(); if (S.k === S.seq.length - 1) stop(); }
function start() { if (!S.seq.length) return; if (S.k >= S.seq.length - 1) S.k = 0, renderItem(); $("play").textContent = "❚❚ Pause"; S.timer = setInterval(() => step(1), +$("speed").value); }
function stop() { if (S.timer) clearInterval(S.timer); S.timer = null; $("play").textContent = "▶ Play"; }
function togglePlay() { S.timer ? stop() : start(); }

function chip(a) { return h("span", { class: "chip " + a }, SHORT[a]); }
function verdict(p) { return h("span", { class: "chip " + (p ? "pass" : "fail") }, p ? "correct" : "wrong"); }

const TIER = { always_small: "Luna", always_large: "Opus" };
function step1(it) {
  if (S.router === "static") return h("div", { class: "step" }, h("div", { class: "num" }, "1"), h("div", {},
    h("h4", {}, "No classification"),
    h("p", { class: "why" }, "Static routing does not read the request. Every request of this dataset goes to the same model.")));
  return h("div", { class: "step" }, h("div", { class: "num" }, "1"), h("div", {},
    h("h4", {}, "Classify the request"),
    h("p", { class: "why" }, "A small classifier assigns the request to one of the categories the rule was built on. The router never reads the model's answer." + (S.router === "v1" ? " The label is the one recorded in the v1 routed run." : "")),
    h("span", { class: "chip" }, it.category), h("span", { class: "small" }, "  confidence " + (it.confidence == null ? "n/a" : it.confidence.toFixed(2))),
    it.confidence != null ? h("span", { class: "confbar" }, h("i", { style: `width:${100 * it.confidence}%` })) : null));
}
function evidenceLine(pi) {
  if (!pi) return "";
  return ` Dev evidence: Luna passed ${pi.dev_luna_pass} of ${pi.dev_n}, Opus passed ${pi.dev_opus_pass} of ${pi.dev_n}.`;
}
function step2(it, d) {
  const title = isV3() ? "Look up the frozen rule for this category" : S.router === "static" ? "Use the fixed model for this dataset" : "Look up the frozen policy for this category";
  let why2, extra = null;
  if (S.router === "static") {
    const vi = d.version_info, r = vi.dev_pass_rate;
    why2 = `Fixed model for this dataset, no category. Rule: ${vi.rule}. For reference, the dev pass rates on ${vi.n_dev} requests were Luna ${pct(r.luna)}, Sonnet ${pct(r.sonnet)}, Opus ${pct(r.opus)}.`;
  } else if (!isV3()) {
    const pi = it.policy_info;
    if (it.why === "unknown_category") why2 = "This category is not in the frozen policy, so the request goes to the strongest model (Opus).";
    else why2 = `Policy for this category: ${pi.policy} (${TIER[pi.policy] || pi.policy}). ${pi.reason ? "Reason recorded when it was frozen: " + pi.reason + "." : ""}${evidenceLine(pi)}`;
  } else if (it.why === "unknown_category") why2 = "This category is not in the frozen policy, so the request goes to the strongest model.";
  else if (it.why === "thin_category") why2 = `Fewer than 5 dev requests fell in this category, so the rule uses the dataset-level choice (${SHORT[d.dataset_level_choice]}).`;
  else why2 = d.lambda == null
    ? "Score = accuracy points gained over Luna on the dev set. Cost is not counted at λ = ∞. Ties go to the cheaper model."
    : `Score = accuracy points gained over Luna on the dev set, minus extra cost converted to points at λ = ${lamText(d.lambda)} per 1,000 answers per point. The highest score wins; ties go to the cheaper model.`;
  const sc = it.scores;
  if (sc) extra = h("div", { class: "scores" }, ...ARMS.map((a) => h("div", { class: it.chosen === a && it.why === "rule" ? "win" : "" }, SHORT[a], h("b", {}, sgn(sc[a], 2)), a === "luna" ? "baseline" : "score")));
  return h("div", { class: "step" }, h("div", { class: "num" }, "2"), h("div", {},
    h("h4", {}, title),
    h("p", { class: "why" }, why2 + (isV3() && it.category_dev_n != null ? ` (${it.category_dev_n} dev requests in this category.)` : "")),
    extra, h("div", { style: "margin-top:8px" }, "Chosen: ", chip(it.chosen))));
}
function renderItem() {
  const d = S.data;
  if (!d || d.router !== S.router) return;  // data for another version is still loading
  const fr = S.ov.datasets.find((x) => x.id === S.ds);
  const rl = d.router_label;
  $("setting").textContent = isV3()
    ? `${d.label} · ${rl} · ${S.source === "gold" ? "gold-tuned" : "judge-tuned"} rule at ${S.point} (λ = ${lamText(d.lambda)}) · router hash ${fr.router_sha256.slice(0, 12)}… · change the dial in the Results tab`
    : `${d.label} · ${rl} · one frozen operating point · config hash ${(d.version_info.sha256 || "").slice(0, 12)}…`;
  if (!S.seq.length) {
    $("reqcard").replaceChildren(h("div", { class: "small" }, "No requests match this filter at this setting."));
    $("pipe").replaceChildren(); $("tally").replaceChildren(); renderFlow(); return;
  }
  const it = S.seq[S.k], c = usedAns(it), o = it.answers.opus;
  $("reqcard").replaceChildren(
    h("div", { class: "small" }, `Request ${S.k + 1} of ${S.seq.length}${S.filter !== "all" ? " (filtered)" : ""} · ${it.id} · ${it.subset}`),
    h("pre", { class: "txt" }, it.prompt),
    h("div", { class: "small", style: "margin-top:8px" }, "Reference answer (scoring: " + (it.metric || "n/a") + "): ", h("code", {}, it.reference || "(scored by a program, no single reference)")));

  const s1 = step1(it), s2 = step2(it, d);
  const s3 = h("div", { class: "step" }, h("div", { class: "num" }, "3"), h("div", {},
    h("h4", {}, S.router === "v1" ? "Use the answer from the recorded v1 routed run (" + NAME[it.chosen] + ")" : "Use the recorded answer from " + NAME[it.chosen]),
    h("p", { class: "why" }, `Cost ${usd(c.usd)} · latency ${ms(c.ms)}` + (S.router === "v1" ? ". This answer was given when the v1 router ran; it can differ from the cached always-" + SHORT[it.chosen] + " answer." : "")),
    h("pre", { class: "txt" }, c.text + (c.cut ? "\n[answer shortened for display]" : "")),
    h("div", { class: "verdict" }, "Scored against the reference: ", verdict(c.pass)),
    liveBlock(it)));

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
    h("div", {}, h("h6", {}, "All three models' cached answers"),
      h("div", { class: "three" }, ...ARMS.map((a) => { const x = it.answers[a]; return h("div", { class: "card" }, chip(a), " ", verdict(x.pass), h("div", { class: "small" }, `${usd(x.usd)} · ${ms(x.ms)}`), h("pre", { class: "txt" }, x.text)); })))));
  $("pipe").replaceChildren(s1, s2, s3, s4);
  renderTally(); renderFlow();
}

function renderTally() {
  const shown = S.seq.slice(0, S.k + 1), n = shown.length;
  let rp = 0, op = 0, ru = 0, ou = 0; const mix = { luna: 0, sonnet: 0, opus: 0 };
  for (const it of shown) { const c = usedAns(it), o = it.answers.opus; rp += c.pass; op += o.pass; ru += c.usd; ou += o.usd; mix[it.chosen]++; }
  const full = S.filter === "all" && n === S.data.n;
  const row = cur().rows.find((r) => r.dataset === S.ds);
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
  p.classList.toggle("hide", S.mode !== "live"); $("modehelp").classList.toggle("hide", S.mode !== "live");  // the switch already says Offline
  p.textContent = S.mode !== "live" ? "OFFLINE · $0" : L.armed ? `ONLINE · ${money(L.spent)} of ${money(L.cap)} used` : "ONLINE · not armed";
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
  if (!L.available) { el.replaceChildren(h("h3", {}, "Online mode is not available"), h("p", { class: "small" }, L.reason || "Unknown reason.")); return; }
  const kids = [h("h3", {}, "Online mode: real calls to Amazon Bedrock (paid)"),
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

const ARM_ORDER = ["opus", "sonnet", "luna"];
function policyArms() {
  const d = S.data || {}, set = new Set(Object.values(d.policy || {}));
  if (d.dataset_level_choice) set.add(d.dataset_level_choice);
  return ARM_ORDER.filter((a) => set.has(a)).map((a) => SHORT[a]).join("-");
}
/* "v3 / L80 / live Decider / Opus-Sonnet-Luna": the configuration a result was produced with */
function cfgLine(r) {
  const param = r.router === "v3" ? r.point : r.router === "static" ? "fixed model" : "frozen tier map";
  const dec = r.router === "static" ? "no classification" : r.live_decider ? "live Decider" : r.how === "decider" ? "live Decider" : r.how === "manual" ? "category by hand" : "recorded label";
  return h("div", { class: "small", id: "cfgline", style: "margin:4px 0" }, h("b", {}, "Configuration: "), [r.router, param, dec, policyArms()].filter(Boolean).join(" / "));
}
function liveSelectors(it) {
  const ver_ = h("select", { id: "livever", "aria-label": "Router version" }, ...RTS.map((id) => { const v = ver(id); const o = h("option", { value: id }, v.label + (v.available ? "" : " (not available)")); if (!v.available) { o.disabled = true; o.title = v.reason; } return o; }));
  ver_.value = S.router;
  const par = h("select", { id: "livepoint", "aria-label": "Version parameter" });
  if (isV3()) { par.replaceChildren(...POINTS.map((p) => h("option", { value: p }, p + (S.cmp[S.source] ? ` (λ ${lamText(S.cmp[S.source].versions.v3.points[p].lambda)})` : "")))); par.value = S.point; }
  else { par.replaceChildren(h("option", { value: "" }, S.router === "static" ? "fixed model (not selectable)" : "frozen tier map (not selectable)")); par.disabled = true; }
  ver_.addEventListener("change", async () => { S.keepId = it.id; await setRouter(ver_.value); });
  par.addEventListener("change", async () => { S.keepId = it.id; S.point = par.value; writeHash(); syncSegs(); renderDial(); await loadItems(); });
  return h("div", { class: "small", id: "liveselectors", style: "display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-bottom:4px" },
    h("label", {}, "Version ", ver_), h("label", {}, isV3() ? "Dial position " : "Mapping ", par));
}
function decisionPanel(r) {
  const rec = r.recorded, lv = r.live_decider;
  if (!rec || !lv) return null;
  const conf = (x) => (x == null ? "n/a" : x.toFixed(2));
  const rows = [["Category", rec.category, lv.category], ["Confidence", conf(rec.confidence), conf(lv.confidence)],
    ["Decider latency", "n/a (recorded)", ms(lv.latency_ms)], ["Routes to", NAME[rec.chosen], NAME[lv.chosen]]];
  return h("div", { class: "liveres", id: "decpanel" }, h("h5", {}, "Routing label: recorded vs live Decider"),
    h("table", { class: "cmp" }, h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Recorded"), h("th", {}, "Live Decider"))),
      h("tbody", {}, rows.map((x) => h("tr", {}, h("td", {}, x[0]), h("td", {}, x[1]), h("td", {}, x[2]))))),
    lv.agree ? h("div", { class: "small", id: "decverdict" }, "The labels agree" + (lv.same_model ? "." : ", but the model differs."))
      : h("div", { class: "callout warn", id: "decverdict" }, `The labels disagree. The live run used the live label (${lv.category}, routed to ${NAME[lv.chosen]}). The recorded numbers elsewhere on this page use the recorded label (${rec.category}, ${NAME[rec.chosen]}).`));
}
function liveBlock(it) {
  const L = S.live || {};
  if (S.mode !== "live") return h("div", { class: "small", style: "margin-top:8px" }, "This is the recorded answer. Switch to Online (top of the page, paid) to run the same request on Bedrock.");
  if (!L.armed) return h("div", { class: "small", style: "margin-top:8px" }, "Online mode is selected but not armed. Arm it in the panel at the top of the page.");
  const keyBase = `${S.router}|${S.ds}|${S.source}|${S.point}|${it.id}`;
  const out = h("div", {}), prev = h("div", {}), cmp = h("input", { type: "checkbox" });
  const canDec = S.router !== "static" && !!L.decider;
  const dec = h("input", { type: "checkbox", id: "livedec" });
  if (canDec) dec.checked = S.deciderPref !== "recorded"; else dec.disabled = true;
  const selRow = liveSelectors(it);
  const decWhy = S.router === "static" ? "Static routing has no classification." : !L.decider ? "Decider not running: start it with `routing-demo decider start`." : "";
  const decLabel = h("label", { class: "small", id: "livedeclabel", style: "display:block;margin:6px 0" }, dec, " Classify with the local Decider (live)", decWhy ? h("span", { class: "err" }, "  " + decWhy) : h("span", {}, "  Off: use the recorded label."));
  const key = () => keyBase + (dec.checked ? "|d" : "");
  const btn = h("button", { class: "btn live", disabled: "" }, "Run this request live");
  const note = h("span", { class: "small" }, " estimating worst-case cost…");
  const body = (extra) => ({ mode: "item", router: S.router, ds: S.ds, ...(isV3() ? { source: S.source, point: S.point } : {}), id: it.id, compare_opus: cmp.checked, live_decider: dec.checked, ...extra });
  const refresh = async () => {
    btn.setAttribute("disabled", ""); prev.replaceChildren();
    try {
      const r = await post("/api/live/route", body());
      const arms = r.chosen === "opus" || !cmp.checked ? [r.chosen] : [r.chosen, "opus"];
      const worst = arms.reduce((t, a) => t + (r.worst_usd ? r.worst_usd[a] : 0), 0);
      btn.textContent = `Run this request live (up to ${money(worst)})`; btn.removeAttribute("disabled");
      note.className = "small";
      note.textContent = ` Routes to ${SHORT[r.chosen]}. Typical cost is near the recorded ${money(usedAns(it).usd)}; the worst case assumes a maximum-length answer.`;
      const pnl = decisionPanel(r); prev.replaceChildren(cfgLine(r), ...(pnl ? [pnl] : []));
    } catch (e) { note.textContent = " " + e.message; note.className = "err"; }
  };
  const show = () => { if (S.liveRes[key()]) showLive(out, S.liveRes[key()], it); else out.replaceChildren(); };
  cmp.addEventListener("change", refresh);
  dec.addEventListener("change", () => { S.deciderPref = dec.checked ? "live" : "recorded"; show(); refresh(); });
  btn.addEventListener("click", async () => {
    btn.setAttribute("disabled", ""); btn.textContent = "Calling Bedrock…";
    try { const r = await post("/api/live/run", body()); S.liveRes[key()] = r; S.live = { ...S.live, ...r.session, armed: true }; renderPill(); renderLivePanel(); showLive(out, r, it); }
    catch (e) { out.replaceChildren(h("div", { class: "err" }, e.message)); }
    btn.textContent = "Run again"; btn.removeAttribute("disabled");
  });
  show();
  refresh();
  return h("div", { style: "margin-top:10px" }, selRow, decLabel, btn, " ", it.chosen === "opus" ? null : h("label", { class: "small" }, cmp, " also run Opus live"), note, prev, out);
}
function showLive(box, r, it) {
  const pnl = decisionPanel(r);
  box.replaceChildren(cfgLine(r), ...(pnl ? [pnl] : []), ...r.results.map((x) => {
    if (x.error) return h("div", { class: "liveres" }, h("h5", {}, "Live · " + NAME[x.arm]), h("div", { class: "err" }, x.error));
    const base = x.arm === it.chosen ? usedAns(it) : it.answers[x.arm];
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
function fillCustomCats() {
  const cds = $("cds"); if (!cds || !S.ov) return;
  const cats = S.ov.version_categories[S.router][cds.value] || [];
  const none = S.router === "static";
  $("ccat").replaceChildren(h("option", { value: "" }, none ? "Not used: static does not classify" : "Let the Decider choose (local, free)"), ...cats.map((c) => h("option", { value: c }, c)));
  $("ccat").disabled = none;
  $("cout").replaceChildren();
}
function wireCustom() {
  $("cds").replaceChildren(...S.ov.datasets.map((d) => h("option", { value: d.id }, d.label)));
  $("cds").value = S.ds;
  fillCustomCats(); $("cds").addEventListener("change", () => { fillCustomCats(); updateCustomButtons(); });
  $("croute").addEventListener("click", () => customCall("/api/live/route"));
  $("crun").addEventListener("click", () => customCall("/api/live/run"));
  $("ctext").addEventListener("input", updateCustomButtons);
  updateCustomButtons();
}
function updateCustomButtons() {
  const L = S.live || {}, has = $("ctext").value.trim().length > 0;
  $("croute").disabled = !has;
  $("crun").disabled = !(has && S.mode === "live" && L.armed);
  $("cnote").textContent = S.mode !== "live" ? "Running needs Online mode (paid)." : !L.armed ? "Arm Online mode at the top of the page to run." : "";
}
async function customCall(path) {
  const out = $("cout"); out.replaceChildren(h("div", { class: "small" }, path.endsWith("run") ? "Calling Bedrock…" : "Routing…"));
  const body = { mode: "custom", router: S.router, ds: $("cds").value, ...(isV3() ? { source: S.source, point: S.point } : {}), prompt: $("ctext").value, category: $("ccat").value, compare_opus: $("ccmp").checked };
  try {
    const r = await post(path, body);
    if (r.need_category) { out.replaceChildren(h("div", { class: "callout warn" }, r.reason + " Choose a category in the list above and try again.")); return; }
    out.replaceChildren(...customView(r, path.endsWith("run")));
    if (r.session) { S.live = { ...S.live, ...r.session, armed: true }; renderPill(); renderLivePanel(); }
  } catch (e) { out.replaceChildren(h("div", { class: "err" }, e.message)); }
}
function customView(r, ran) {
  const how = { decider: "classified by the local Decider", manual: "category chosen by you", static: "static routing does not classify" }[r.how];
  const pi = r.policy_info;
  let why;
  if (r.router === "static") why = `Fixed model for this dataset, chosen on ${pi.n_dev} dev requests.`;
  else if (r.router !== "v3") why = r.why === "unknown_category" ? "Category not in the frozen policy, so Opus."
    : `Policy ${pi.policy} (${TIER[pi.policy] || pi.policy}).${evidenceLine(pi)}`;
  else why = r.why === "unknown_category" ? "Category not in the frozen policy, so the strongest model." : r.why === "thin_category" ? "Fewer than 5 dev requests in this category: dataset-level choice." : "Highest rule score.";
  const t2 = r.router === "v3" ? "Frozen rule at " + S.point + (r.lambda == null ? " (λ = ∞)" : ` (λ = ${lamText(r.lambda)})`) : `Frozen ${r.router_label} ${r.router === "static" ? "choice" : "policy"}`;
  const cards = [h("div", { class: "step" }, h("div", { class: "num" }, "1"), h("div", {}, h("h4", {}, "Category"), h("p", { class: "why" }, how + (r.confidence != null ? `, confidence ${r.confidence.toFixed(2)}` : "") + "."), r.category ? h("span", { class: "chip" }, r.category) : null)),
    h("div", { class: "step" }, h("div", { class: "num" }, "2"), h("div", {}, h("h4", {}, t2), h("p", { class: "why" }, why),
      r.scores ? h("div", { class: "scores" }, ...ARMS.map((a) => h("div", { class: r.chosen === a && r.why === "rule" ? "win" : "" }, SHORT[a], h("b", {}, sgn(r.scores[a], 2)), a === "luna" ? "baseline" : "score"))) : null,
      h("div", { style: "margin-top:8px" }, "Chosen: ", chip(r.chosen), r.worst_usd ? h("span", { class: "small" }, `   worst-case cost ${money(r.worst_usd[r.chosen])}${r.chosen !== "opus" ? ` (Opus ${money(r.worst_usd.opus)})` : ""}`) : null)))];
  if (ran) {
    const box = h("div", {});
    box.replaceChildren(...r.results.map((x) => x.error ? h("div", { class: "liveres" }, h("h5", {}, "Live · " + NAME[x.arm]), h("div", { class: "err" }, x.error)) :
      h("div", { class: "liveres" }, h("h5", {}, "Live result · ", chip(x.arm)), h("div", { class: "small" }, `Cost ${usd(x.usd)} · latency ${ms(x.ms)} · tokens ${x.in} in / ${x.out} out · not scored (no reference answer)`), h("pre", { class: "txt" }, x.text + (x.cut ? "\n[answer shortened for display]" : "")))),
      h("div", { class: "small" }, `Session: ${money(r.session.spent)} of ${money(r.session.cap)} used.`));
    cards.push(h("div", { class: "step" }, h("div", { class: "num" }, "3"), h("div", {}, h("h4", {}, "Live answer"), box)));
  }
  return cards;
}

/* ---------------------------------------------------------------- compare tab */
const SHAPE = { fixed: "circle", static: "diamond", v1: "triangle", v2: "square", v3: "ring" };
function cmpEntries() {
  const C = S.cmp[S.source], ds = S.cmpds, out = [];
  const pick = (rows) => rows.find((r) => r.dataset === ds);
  const add = (e) => out.push(e);
  for (const a of ARMS) {
    const f = C.fixed[a], r = ds === "pooled" ? null : pick(f.rows);
    const n = ds === "pooled" ? S.ov.n_items : r.n;
    add({ key: "always-" + a, group: "fixed", color: COLOR[a], label: "Always " + SHORT[a], acc: ds === "pooled" ? f.pooled.accuracy : r.accuracy, usd: ds === "pooled" ? f.pooled.usd : r.usd,
      mix: { luna: 0, sonnet: 0, opus: 0, [a]: n }, ci: r && r.wilson95, tag: "committed", version: null });
  }
  for (const v of ["static", "v1", "v2"]) {
    const e = C.versions[v], r = ds === "pooled" ? null : pick(e.rows), P = e.pooled;
    add({ key: v, group: v, color: VCOLOR[v], label: ver(v).label, acc: r ? r.accuracy : P.accuracy, usd: r ? r.routed_usd : P.usd, mix: r ? r.mix : P.mix, ci: r && r.wilson95, tag: e.verified ? "verified" : "computed", version: v });
  }
  for (const p of POINTS) {
    const c = C.versions.v3.points[p], r = ds === "pooled" ? null : pick(c.rows), P = c.pooled;
    add({ key: "v3-" + p, group: "v3", color: VCOLOR.v3, label: "v3 · " + p, acc: r ? r.accuracy : P.accuracy, usd: r ? r.routed_usd : P.usd, mix: r ? r.mix : P.mix, ci: r && r.wilson95, tag: "verified", version: "v3", point: p });
  }
  return out;
}
function niceStep(range, target = 5) {
  const raw = range / target, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  for (const m of [1, 2, 5, 10]) if (raw <= m * mag) return m * mag;
  return 10 * mag;
}
function jump(e) {
  if (!e.version) return;
  S.router = e.version; if (e.point) S.point = e.point;
  T.step = STEP_OF[S.router] || T.step; syncSegs(); applyVersion(); setView("route"); renderTalk(); loadItems();
}
function renderCompare() {
  if (!S.ov) return;
  const E = cmpEntries(), opus = E.find((e) => e.key === "always-opus"), pooled = S.cmpds === "pooled";
  const dsLabel = pooled ? "" : S.ov.datasets.find((d) => d.id === S.cmpds).label;
  $("cmpwarn").classList.toggle("hide", S.source !== "judge");
  syncSegs();
  // chart
  const svg = $("cmpchart"), W = 760, H = 400, m = { l: 58, r: 24, t: 16, b: 50 };
  const xs = E.map((e) => e.usd), ys = E.map((e) => 100 * e.acc);
  const ystep = niceStep(Math.max(...ys) - Math.min(...ys) || 1), ymin = Math.floor(Math.min(...ys) / ystep) * ystep - (Math.min(...ys) % ystep === 0 ? ystep : 0), ymax = Math.min(100, Math.ceil(Math.max(...ys) / ystep) * ystep + (Math.max(...ys) % ystep === 0 ? ystep : 0));
  const xstep = niceStep(Math.max(...xs)), xmax = Math.ceil(Math.max(...xs) * 1.04 / xstep) * xstep;
  const X = (v) => m.l + (v / xmax) * (W - m.l - m.r), Y = (v) => H - m.b - ((v - ymin) / (ymax - ymin)) * (H - m.t - m.b);
  const NS = "http://www.w3.org/2000/svg";
  const n = (t, a, txt) => { const e = document.createElementNS(NS, t); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); if (txt != null) e.textContent = txt; return e; };
  svg.replaceChildren();
  for (let v = ymin; v <= ymax + 1e-9; v += ystep) svg.append(n("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: "axis" }), n("text", { x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, +v.toFixed(2) + "%"));
  const fmtX = (v) => "$" + (+v.toFixed(2));
  for (let v = 0; v <= xmax + 1e-9; v += xstep) svg.append(n("text", { x: X(v), y: H - m.b + 18, "text-anchor": "middle" }, fmtX(v)));
  const xl = pooled ? `Pooled answer cost for all ${S.ov.n_items.toLocaleString()} requests (USD, sum over nine datasets)` : `Answer cost for the ${E[0].mix.luna + E[0].mix.sonnet + E[0].mix.opus} ${dsLabel} requests (USD)`;
  const yl = pooled ? "Pooled accuracy (mean of 9 datasets)" : `Accuracy on ${dsLabel}`;
  svg.append(n("text", { x: (W + m.l) / 2, y: H - 8, "text-anchor": "middle" }, xl), n("text", { x: 14, y: (H - m.b) / 2, "text-anchor": "middle", transform: `rotate(-90 14 ${(H - m.b) / 2})` }, yl));
  const v3 = E.filter((e) => e.group === "v3");
  svg.append(n("polyline", { points: v3.map((e) => X(e.usd) + "," + Y(100 * e.acc)).join(" "), fill: "none", stroke: VCOLOR.v3, "stroke-width": 2, "stroke-dasharray": "5 4", opacity: .7 }));
  const tip = $("cmptip");
  const showTip = (e, cx, cy) => {
    const mix = e.mix, ci = e.ci ? ` (95% ${pct(e.ci[0])} to ${pct(e.ci[1])})` : "";
    const dOp = 100 * (e.acc - opus.acc), cheap = 100 * (opus.usd - e.usd) / opus.usd;
    tip.replaceChildren(h("b", {}, e.label), `Accuracy ${pct(e.acc)}${ci}`, h("br"), `Cost ${usd(e.usd)} · ${cheap >= 0 ? cheap.toFixed(1) + "% cheaper" : Math.abs(cheap).toFixed(1) + "% dearer"} than Opus`, h("br"),
      `${sgn(dOp)} pts vs Opus · mix ${mix.luna}/${mix.sonnet}/${mix.opus}`, h("br"), e.tag);
    tip.classList.remove("hide");
    tip.style.left = Math.min(Math.max(cx / W * 100, 14), 66) + "%"; tip.style.top = Math.max(cy / H * 100 - 24, 0) + "%";
  };
  const hideTip = () => tip.classList.add("hide");
  const shape = (e, x, y, sel) => {
    const base = { class: "shape", fill: e.color, stroke: "var(--panel)", "stroke-width": 2 };
    switch (SHAPE[e.group]) {
      case "diamond": return n("path", { ...base, d: `M${x} ${y - 9}L${x + 9} ${y}L${x} ${y + 9}L${x - 9} ${y}Z` });
      case "triangle": return n("path", { ...base, d: `M${x} ${y - 9}L${x + 9} ${y + 7}L${x - 9} ${y + 7}Z` });
      case "square": return n("rect", { ...base, x: x - 7, y: y - 7, width: 14, height: 14 });
      case "ring": return n("circle", { class: "shape", cx: x, cy: y, r: 5.5, fill: "var(--panel)", stroke: e.color, "stroke-width": 2.5 });
      default: return n("circle", { ...base, cx: x, cy: y, r: 7 });
    }
  };
  for (const e of E) {
    const x = X(e.usd), y = Y(100 * e.acc), clickable = !!e.version;
    const g = n("g", { class: "mk", tabindex: "0", role: clickable ? "button" : "img", "aria-label": `${e.label}: accuracy ${pct(e.acc)}, cost ${usd(e.usd)}${clickable ? ". Opens it on the Router tab." : ""}` });
    if (!clickable) g.style.cursor = "default";
    g.append(shape(e, x, y));
    g.addEventListener("mouseenter", () => showTip(e, x, y)); g.addEventListener("focus", () => showTip(e, x, y));
    g.addEventListener("mouseleave", hideTip); g.addEventListener("blur", hideTip);
    if (clickable) { g.addEventListener("click", () => jump(e)); g.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); jump(e); } }); }
    svg.append(g);
    if (e.group !== "v3" || e.point === "L50" || e.point === "L86") svg.append(n("text", { x: x + (e.group === "v3" ? 0 : 12), y: y + (e.group === "v3" ? -12 : 4), "text-anchor": e.group === "v3" ? "middle" : "start", class: "pt-lbl" }, e.group === "v3" ? e.point : e.label.replace("Always ", "")));
  }
  $("cmpchart").setAttribute("aria-label", `Accuracy versus answer cost, ${pooled ? "pooled over nine datasets" : dsLabel}, for every router version`);
  // legend: clickable for versions
  const legend = [["Always Luna", COLOR.luna, null], ["Always Sonnet", COLOR.sonnet, null], ["Always Opus", COLOR.opus, null], ["Static", VCOLOR.static, "static"], ["v1", VCOLOR.v1, "v1"], ["v2", VCOLOR.v2, "v2"], ["v3 (L50 to L86)", VCOLOR.v3, "v3"]];
  $("cmplegend").replaceChildren(...legend.map(([t, c, v]) => v ? h("button", { type: "button", style: "--c:" + c, onclick: () => jump({ version: v }) }, t) : h("span", { style: "--c:" + c }, t)));
  const same = E.find((e) => e.key === "static");
  const coincide = same.usd === opus.usd && same.acc === opus.acc ? " Static is the same point as Always Opus here, so the two markers overlap." : "";
  $("cmpaxes").textContent = (pooled ? "X: pooled answer cost in USD for all 2,697 requests (sum of nine datasets). Y: pooled accuracy, the unweighted mean of the nine datasets. Up and to the left is better. Diamond: static, triangle: v1, square: v2, rings joined by a dashed line: v3 dial positions."
    : `X: answer cost in USD for this dataset's requests. Y: accuracy on ${dsLabel}. One dataset has about 300 requests, so differences of a point or two are within noise (intervals are in the table).`) + coincide;
  // table
  const rowsHtml = E.map((e) => {
    const dOp = 100 * (e.acc - opus.acc), cheap = 100 * (opus.usd - e.usd) / opus.usd, clickable = !!e.version;
    const badge = e.tag === "verified" ? h("span", { class: "badge-ok", title: "Checked against the committed held-out result file at startup" }, "verified") : e.tag === "computed" ? h("span", { class: "badge-calc", title: "No committed result file: computed from cached answers" }, "computed") : h("span", { class: "badge-ok", title: "Read from the committed result file" }, "committed");
    const tr = h("tr", { class: clickable ? "" : "fixed", ...(clickable ? { tabindex: "0", "aria-label": `${e.label}: open on the Router tab` } : {}) },
      h("td", {}, h("span", { class: "dot", style: "background:" + e.color + ";margin-right:6px" }), e.label),
      h("td", {}, pct(e.acc), e.ci ? h("span", { class: "ci" }, pct(e.ci[0]) + " – " + pct(e.ci[1])) : null),
      h("td", {}, usd(e.usd)),
      h("td", { class: cheap > 0 ? "pos" : cheap < 0 ? "neg" : "" }, e.key === "always-opus" ? "baseline" : cheap >= 0 ? cheap.toFixed(1) + "%" : Math.abs(cheap).toFixed(1) + "% dearer"),
      h("td", {}, e.key === "always-opus" ? "baseline" : sgn(dOp) + " pts"),
      h("td", {}, mixBar(e.mix), h("span", { class: "ci" }, `${e.mix.luna} / ${e.mix.sonnet} / ${e.mix.opus}`)),
      h("td", {}, badge));
    if (clickable) { tr.addEventListener("click", () => jump(e)); tr.addEventListener("keydown", (ev) => { if (ev.key === "Enter") jump(e); }); }
    return tr;
  });
  $("cmptable").tBodies[0].replaceChildren(...rowsHtml);
}
function wireCompare() {
  $("cmpds").addEventListener("change", (e) => { S.cmpds = e.target.value; writeHash(); renderCompare(); });
  $("cmpsrc").addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    S.source = b.dataset.v; syncSegs(); writeHash(); renderCompare();
    if (isV3()) { renderDial(); await loadItems(); }
    else if (P.key !== pQuery()) pLoad();
  });
}

/* ---------------------------------------------------------------- v3+: the online feedback loop (a simulation) */
const P = { scen: "shift", tol: "5", err: "0", data: null, k: 0, timer: null, key: "", error: null };
const PCOL = { v3: "var(--routed)", plus: "var(--c-static)", opus: "var(--opus)" };
const PLAB = { v3: "v3 (frozen)", plus: "v3+ (feedback loop)", opus: "Always Opus" };
const pQuery = () => `/api/v3plus?ds=${S.ds}&source=${S.source}&point=${S.point}&scenario=${P.scen}&tol=${P.tol}&err=${P.err}`;
function pStop() { if (P.timer) clearInterval(P.timer); P.timer = null; const b = $("pplay"); if (b) b.textContent = "▶ Play"; }
function pStart() {
  if (!P.data) return;
  const last = P.data.windows.length;
  if (P.k >= last) P.k = 1;
  $("pplay").textContent = "❚❚ Pause"; renderV3plus();
  P.timer = setInterval(() => { P.k = Math.min(last, P.k + 1); renderV3plus(); if (P.k >= last) pStop(); }, 700);
}
async function pLoad() {
  pStop();
  const q = pQuery(); P.key = q; P.error = null;
  $("pout").replaceChildren(h("div", { class: "small" }, "Loading…"));
  try { const d = await api(q); if (q !== P.key) return; P.data = d; P.k = d.windows.length; }
  catch (e) { if (q !== P.key) return; P.data = null; P.error = e.message; }
  renderV3plus();
}
function wireV3plus() {
  $("pscen").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    P.scen = b.dataset.v; syncP(); pLoad();
  });
  $("ptol").addEventListener("change", (e) => { P.tol = e.target.value; pLoad(); });
  $("perr").addEventListener("change", (e) => { P.err = e.target.value; pLoad(); });
  $("pplay").addEventListener("click", () => { P.timer ? pStop() : pStart(); });
  $("preset").addEventListener("click", () => { pStop(); if (P.data) P.k = 1; renderV3plus(); });
  syncP();
}
function syncP() { for (const x of $("pscen").children) x.setAttribute("aria-pressed", x.dataset.v === P.scen); $("ptol").value = P.tol; $("perr").value = P.err; }
function pChart(d, k, series, ylab, fmt, bounds) {
  const NS = "http://www.w3.org/2000/svg", W = 520, H = 250, m = { l: 56, r: 14, t: 12, b: 38 };
  const n = (t, a, txt) => { const e = document.createElementNS(NS, t); for (const [kk, v] of Object.entries(a)) e.setAttribute(kk, v); if (txt != null) e.textContent = txt; return e; };
  const all = d.windows.flatMap((w) => Object.keys(PCOL).map((s) => series(w)[s]));
  let lo = Math.min(...all), hi = Math.max(...all); if (hi - lo < 1e-9) { lo -= .01; hi += .01; }
  const pad = (hi - lo) * .08;
  lo = bounds ? Math.max(bounds[0], lo - pad) : lo - pad;
  hi = bounds ? Math.min(bounds[1], hi + pad) : hi + pad;
  if (hi - lo < 1e-9) { hi = lo + .01; }
  const X = (end) => m.l + (end / d.n) * (W - m.l - m.r), Y = (v) => H - m.b - ((v - lo) / (hi - lo)) * (H - m.t - m.b);
  const svg = n("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", role: "img", "aria-label": ylab + " per window of " + d.window + " requests, " + Object.keys(PCOL).map((s) => PLAB[s] + " " + fmt(series(d.windows[k - 1])[s])).join(", ") + ", after " + d.windows[k - 1].end + " of " + d.n });
  for (let i = 0; i <= 4; i++) { const v = lo + (i / 4) * (hi - lo); svg.append(n("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: "axis" }), n("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, fmt(v))); }
  svg.append(n("text", { x: (W + m.l) / 2, y: H - 6, "text-anchor": "middle" }, "Requests seen (window of " + d.window + ")"));
  for (const mv of d.moves) if (mv.at <= d.windows[k - 1].end) svg.append(n("line", { x1: X(mv.at), x2: X(mv.at), y1: m.t, y2: H - m.b, stroke: "var(--sonnet)", "stroke-dasharray": "2 3" }));
  const dash = { v3: "", plus: "", opus: "4 3" };
  for (const s of Object.keys(PCOL)) {
    const shown = d.windows.slice(0, k);
    const pts = shown.map((w) => X(w.end) + "," + Y(series(w)[s])).join(" ");
    svg.append(n("polyline", { points: pts, fill: "none", stroke: PCOL[s], "stroke-width": s === "plus" ? 2.6 : 1.8, "stroke-dasharray": dash[s], opacity: s === "plus" ? 1 : .85 }));
    const tip = shown[shown.length - 1];
    svg.append(n("circle", { cx: X(tip.end), cy: Y(series(tip)[s]), r: s === "plus" ? 4 : 3, fill: PCOL[s] }));
  }
  return svg;
}
function renderV3plus() {
  const out = $("pout");
  if (P.error) { out.replaceChildren(h("div", { class: "small" }, "Could not load: " + P.error)); $("pstatus").textContent = "v3+ simulation could not load."; return; }
  const d = P.data; if (!d) return;
  const k = Math.max(1, Math.min(d.windows.length, P.k)), w = d.windows[k - 1], seen = w.end, done = k === d.windows.length;
  const moves = d.moves.filter((m) => m.at <= seen);
  if (done) $("pstatus").textContent = `v3+ simulation, ${d.label}, ${d.scenario === "shift" ? "drifting" : "steady"} traffic: ${d.n} requests, ${d.moves.length} ladder move${d.moves.length === 1 ? "" : "s"}.`;  // announced once, not every frame
  const accSoFar = (s) => d.windows.slice(0, k).reduce((a, x) => a + x.acc[s] * x.n, 0) / seen;
  const stats = h("div", { class: "stats" },
    ...Object.keys(PCOL).map((s) => stat(PLAB[s], pct(accSoFar(s)), "accuracy so far · cost " + usd(w.cum_usd[s]))),
    stat("Ladder moves", String(moves.length), `after ${seen} of ${d.n} requests`));
  const charts = h("div", { class: "grid g2" },
    h("div", {}, h("h3", {}, "Accuracy per window"), pChart(d, k, (x) => x.acc, "Accuracy", (v) => (100 * v).toFixed(0) + "%", [0, 1])),
    h("div", {}, h("h3", {}, "Cumulative answer cost"), pChart(d, k, (x) => x.cum_usd, "Cumulative cost", (v) => usd(v), [0, Infinity])));
  const legend = h("div", { class: "legend small" }, ...Object.keys(PCOL).map((s) => h("span", { style: "--c:" + PCOL[s] }, PLAB[s])), h("span", { style: "--c:var(--sonnet)" }, "dotted line: a ladder move"));
  const floorOf = (cat) => (d.floors[cat] != null ? pct(d.floors[cat]) : d.params && d.params.default_floor != null ? pct(d.params.default_floor) : "n/a");
  const mvTable = moves.length ? h("table", { class: "cmp" }, h("thead", {}, h("tr", {}, ...["Category", "Move", "Why", "Judged quality", "Floor", "At request"].map((t) => h("th", {}, t)))),
    h("tbody", {}, ...moves.map((m) => h("tr", {}, h("td", {}, m.category), h("td", {}, chip(m.from), " → ", chip(m.to)), h("td", {}, m.why), h("td", {}, pct(m.quality)), h("td", {}, floorOf(m.category)), h("td", {}, m.at))))) : h("p", { class: "small" }, "No category has moved yet.");
  const t = d.totals, row = (s) => h("tr", {}, h("td", {}, PLAB[s]), h("td", {}, pct(t[s].acc)), h("td", {}, pct(t[s].acc_late)), h("td", {}, usd(t[s].usd)), h("td", {}, usd(t[s].usd_late)));
  const totals = h("table", { class: "cmp" }, h("caption", { class: "small" }, "Whole stream of " + d.n + " requests" + (done ? "" : " (shown in full; the charts above are still playing)")),
    h("thead", {}, h("tr", {}, ...["", "Accuracy", "Accuracy, last half", "Cost", "Cost, last half"].map((x) => h("th", {}, x)))), h("tbody", {}, ...Object.keys(PCOL).map(row)));
  const cats = h("table", { class: "cmp" }, h("caption", { class: "small" }, "Per category, at the end of the stream"),
    h("thead", {}, h("tr", {}, ...["Category", "Requests", "Judged", "Start", "End"].map((x) => h("th", {}, x)))),
    h("tbody", {}, ...d.by_category.map((c) => h("tr", {}, h("td", {}, c.category), h("td", {}, c.requests), h("td", {}, c.judged), h("td", {}, chip(c.start)), h("td", {}, chip(c.final))))));
  out.replaceChildren(
    h("div", { class: "callout warn" }, h("b", {}, "Direction, not a held-out result. "), "Judge cost is not counted, and ", d.judge, ", which is an upper bound on a real judge. ",
      `${d.judged} of ${d.n} requests were judged, ${d.explored} explored a cheaper model and ${d.bumped} were bumped up on low Decider confidence.`),
    h("p", { class: "small" }, `${d.label}, ${d.source === "gold" ? "gold-tuned" : "judge-tuned"} v3 at ${d.point}. Floor: Opus's dev pass rate in each category minus ${d.tolerance_pp} points.`),
    stats, charts, legend, h("h3", {}, "Ladder moves"), mvTable, h("h3", {}, "Totals"), totals, cats,
    h("ul", { class: "small" }, ...d.notes.map((x) => h("li", {}, x))));
}

/* ---------------------------------------------------------------- the talk in order */
const T = { data: null, step: "baseline", online: null };
const LIVE_LABEL = { static: "Per-dataset static (hindsight)", v1: "v1", v2: "v2", v3_L50: "v3 at L50", v3_L80: "v3 at L80", cascade: "Cascade", cascade_online: "Cascade, online loop (B)", v3_online: "v3, online loop (B)" };
const JUDGE_INCLUDED = new Set(["cascade_online", "v3_online"]);
async function loadTalk() {
  try { T.data = await api("/api/talk"); } catch (e) { $("tcard").replaceChildren(h("p", { class: "small" }, "Could not load: " + e.message)); return; }
  const hs = new URLSearchParams(location.hash.replace(/^#/, "")).get("step");
  if (hs && T.data.steps.some((s) => s.id === hs)) T.step = hs;
  $("talkmenu").replaceChildren(...T.data.steps.map((s) => h("li", {}, h("a", { href: "#view=talk&step=" + s.id, "data-step": s.id, onclick: (e) => { e.preventDefault(); goTalk(s.id); } },
    h("span", { class: "n" }, s.n ?? ""), h("span", {}, s.menu || s.title.split(":")[0], STEP_OF[s.id] ? h("span", { class: "sub" }, VDESC[s.id][1]) : null)))));
  renderTalk(); setView(S.view, false);
}
async function goTalk(id) {
  const s = T.data.steps.find((x) => x.id === id); if (!s) return;
  T.step = id; setView("talk"); renderTalk();
  if (s.router && ver(s.router).available && s.router !== S.router) { S.router = s.router; syncSegs(); applyVersion(); writeHash(); await loadItems(); }
}
function figRows(d, keys, baselineOnly = false) {
  const f = d.figures;
  const fullRef = Object.values(f).find((r) => r && r.complete) || Object.values(f)[0];
  if (baselineOnly) {
    if (!fullRef) return null;
    const rows = [h("tr", {}, h("td", {}, "Always Opus (recorded)"), h("td", {}, pct(fullRef.opus_acc)), h("td", {}, usd(fullRef.opus_usd)),
      h("td", {}, "baseline"), h("td", {}, "baseline"), h("td", {}, mixBar({ luna: 0, sonnet: 0, opus: fullRef.n }), h("span", { class: "ci" }, `0 / 0 / ${fullRef.n}`)), h("td", {}, fullRef.n))];
    return h("table", { class: "cmp" }, h("caption", { class: "small" }, d.figure_note),
      h("thead", {}, h("tr", {}, ...["Router", "Accuracy", "Cost", "vs Opus", "Cost vs Opus", "Mix L / S / O", "Items"].map((x) => h("th", {}, x)))), h("tbody", {}, ...rows));
  }
  let base = null;
  const rows = keys.filter((k) => f[k]).map((k) => {
    const r = f[k], dp = 100 * (r.acc - r.opus_acc), cheap = 100 * (r.opus_usd - r.usd) / r.opus_usd;
    if (!base || r.complete) base = r;
    const inclJudges = JUDGE_INCLUDED.has(k);
    const label = [LIVE_LABEL[k] || k, inclJudges ? h("span", { class: "tag", title: "Run total includes Opus + Sol judging cost on every answer" }, "incl. judges") : null];
    const itemsCell = r.complete ? String(r.n) : `${r.n} (incomplete; vs Opus on same ${r.n})`;
    return h("tr", {}, h("td", {}, ...label), h("td", {}, pct(r.acc)), h("td", {}, usd(r.usd)), h("td", {}, sgn(dp) + " pts"),
      h("td", {}, cheap >= 0 ? cheap.toFixed(1) + "% cheaper" : Math.abs(cheap).toFixed(1) + "% dearer"), h("td", {}, mixBar(r.mix), h("span", { class: "ci" }, `${r.mix.luna} / ${r.mix.sonnet} / ${r.mix.opus}`)),
      h("td", {}, itemsCell));
  });
  if (!rows.length) return null;
  rows.unshift(h("tr", {}, h("td", {}, "Always Opus (recorded)"), h("td", {}, pct(base.opus_acc)), h("td", {}, usd(base.opus_usd)), h("td", {}, "baseline"), h("td", {}, "baseline"),
    h("td", {}, mixBar({ luna: 0, sonnet: 0, opus: base.n }), h("span", { class: "ci" }, `0 / 0 / ${base.n}`)), h("td", {}, base.n)));
  return h("table", { class: "cmp" }, h("caption", { class: "small" }, d.figure_note),
    h("thead", {}, h("tr", {}, ...["Router", "Accuracy", "Cost", "vs Opus", "Cost vs Opus", "Mix L / S / O", "Items"].map((x) => h("th", {}, x)))), h("tbody", {}, ...rows));
}
function onlineCard(o) {
  if (!o || !o.available) return h("p", { class: "small" }, (o && o.reason) || "The recorded online run is not available.");
  return h("div", {}, h("h3", {}, "B, online: the recorded run (not a simulation)"),
    ...o.routers.map((r) => h("div", { class: "card inner" },
      h("b", {}, LIVE_LABEL[r.online]), h("p", { class: "small" }, "Rule: " + r.rule + "."),
      h("div", { class: "stats" }, stat("Accuracy", pct(r.online_row.acc), "same items, offline: " + pct(r.offline_row.acc)),
        stat("Cost, answers only", usd(r.answers_usd), "offline: " + usd(r.offline_row.usd)), stat("Cost, judges", usd(r.judge_usd), "the run total is " + usd(r.online_row.usd)),
        stat("Policy changes", String(r.events), Object.entries(r.moves).slice(0, 3).map(([k, v]) => k + ": " + v).join(" · ")),
        stat("Judges agree", pct(r.judges_agree), "agreed pass rate " + pct(r.agreed_pass) + " · gold " + pct(r.gold_pass))))),
    h("ul", { class: "small" }, ...o.notes.map((x) => h("li", {}, x))));
}
async function renderTalk() {
  const d = T.data; if (!d) return;
  const i = d.steps.findIndex((x) => x.id === T.step), s = d.steps[i];
  const lam = s.id === "v3" ? " L50 is λ = $" + d.lambdas.L50.toFixed(2) + ", L80 is λ = $" + d.lambdas.L80.toFixed(2) + " per 1,000 answers per accuracy point." : "";
  const acts = [];
  if (s.boards.length) acts.push(h("button", { class: "btn", type: "button", "aria-haspopup": "dialog", onclick: () => openBoards(s.boards, `Board drawing: step ${s.n}, ${s.title.split(":")[0]}`) }, "Show the board drawing"));
  if (s.id === "loop") acts.push(h("button", { class: "btn", type: "button", onclick: () => setView("v3plus") }, "v3+ simulation (not B)"));
  if (s.id === "scoreboard") acts.push(h("button", { class: "btn primary", type: "button", onclick: () => setView("compare") }, "All versions on one chart"));
  const fig = s.id === "baseline" ? figRows(d, [], true) : figRows(d, s.live.filter((k) => s.id !== "loop" || (k !== "cascade_online" && k !== "v3_online")));
  const figBlock = s.id === "loop" ? null : (fig || h("p", { class: "small" }, "No recorded figure for this step."));
  const prev = d.steps[i - 1], next = d.steps[i + 1];
  $("tcard").replaceChildren(
    h("p", { class: "eyebrow" }, (s.n ? `Demo step ${s.n} · ` : "") + `slide ${s.slide}`),
    h("h2", { id: "ttitle" }, s.title),
    h("p", { class: "say" }, s.say),
    h("div", { class: "callout" }, h("b", {}, "Set before any result. "), s.tolerance + lam),
    h("div", { class: "actions" }, ...acts),
    h("h3", {}, "Components"), h("dl", { class: "parts" }, ...s.parts.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)])),
    s.id === "loop" ? null : h("h3", {}, "Recorded figures"), figBlock,
    h("div", { id: "tonline" }, s.id === "loop" ? h("p", { class: "small" }, "Loading the recorded online run…") : null),
    h("p", { class: "small" }, s.sim),
    h("details", {}, h("summary", {}, "Read with care"), h("ul", { class: "care small" }, ...d.caveats.map((x) => h("li", {}, x)))),
    h("div", { class: "actions stepnav" },
      prev ? h("button", { class: "btn", type: "button", onclick: () => goTalk(prev.id) }, "◀ " + prev.title.split(":")[0]) : null,
      next ? h("button", { class: "btn", type: "button", onclick: () => goTalk(next.id) }, next.title.split(":")[0] + " ▶") : null));
  for (const a of document.querySelectorAll(".menu a[data-step]")) {
    if (S.view === "talk" && a.dataset.step === T.step) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  if (s.id === "loop") {
    if (!T.online) { try { T.online = await api("/api/online"); } catch (e) { T.online = { available: false, reason: "Could not load: " + e.message }; } }
    if (T.step === s.id && $("tonline")) $("tonline").replaceChildren(onlineCard(T.online));
  }
}
async function goStep(s, where) {
  if (s.router !== S.router) { S.router = s.router; syncSegs(); applyVersion(); }
  if (where === "flowcard") F.auto = true;
  setView("route"); loadItems(); requestAnimationFrame(() => $(where).scrollIntoView());
}

boot();
