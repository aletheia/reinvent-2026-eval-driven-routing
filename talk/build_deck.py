"""Rebuild COM322.pptx on the re:Invent template: storyline v9 (problem first, static router, v1 -> v2 -> v3, cascade).

Every number comes from the repo on main (BENCHMARK.md, board/*, demo/data/live/plan.json); notes name the source.
"""
import copy
import sys

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

SRC, OUT = sys.argv[1], sys.argv[2]
p = Presentation(SRC)
L = {l.name: l for l in p.slide_layouts}

WHITE, ORANGE = RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xFF, 0x62, 0x00)
GREY, MUTED = RGBColor(0xB5, 0xB1, 0xA9), RGBColor(0x7E, 0x7A, 0x72)
CARD, CARD2 = RGBColor(0x1E, 0x1E, 0x1E), RGBColor(0x26, 0x26, 0x26)
GREEN, RED, BLUE = RGBColor(0x6E, 0xE7, 0x50), RGBColor(0xFF, 0x4D, 0x8B), RGBColor(0x05, 0x78, 0xFF)
X0, W = 0.38, 12.58


def new(layout, title=None, notes=""):
    s = p.slides.add_slide(L[layout])
    if title is not None and s.shapes.title is not None:
        s.shapes.title.text = title
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def text(s, x, y, w, h, runs, size=16, color=WHITE, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    """runs: str, or list of paragraphs; a paragraph is str or list of (text, {size,color,bold})."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", 0)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        pp = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pp.alignment = align
        pp.space_after = Pt(6)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = pp.add_run()
            r.text = t
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.color.rgb = o.get("color", color)
    return tb


def label(s, x, y, w, t, color=GREY):
    return text(s, x, y, w, 0.3, t.upper(), size=11, color=color, bold=True)


def box(s, x, y, w, h, fill=CARD, line=None, shape=MSO_SHAPE.RECTANGLE, name=None):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    b.fill.solid()
    b.fill.fore_color.rgb = fill
    if line is None:
        b.line.fill.background()
    else:
        b.line.color.rgb = line
        b.line.width = Pt(1.5)
    b.shadow.inherit = False
    if name:
        b.name = name
    b.text_frame.text = ""
    return b


def card(s, x, y, w, h, head, body, accent=ORANGE, head_size=18, body_size=14, fill=CARD):
    box(s, x, y, w, h, fill)
    text(s, x + 0.2, y + 0.18, w - 0.4, 0.5, head, size=head_size, bold=True, color=accent)
    text(s, x + 0.2, y + 0.18 + head_size / 72 * 1.6, w - 0.4, h - 0.6, body, size=body_size, color=WHITE)


def stat(s, x, y, w, big, small, color=ORANGE, size=54):
    text(s, x, y, w, 1.0, big, size=size, bold=True, color=color)
    text(s, x, y + size / 72 * 1.25, w, 0.6, small, size=14, color=GREY)


def demo_tag(s, step):
    box(s, 11.36, 0.42, 1.6, 0.36, ORANGE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 11.36, 0.45, 1.6, 0.32, f"DEMO · STEP {step}", size=11, bold=True, color=RGBColor(0, 0, 0), align=PP_ALIGN.CENTER)


def table(s, x, y, w, rows, col_w, header=True, size=13, row_h=0.36, highlight=None):
    shp = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    t = shp.table
    tbl = shp._element.graphic.graphicData.tbl
    tbl.getparent()  # keep
    style = tbl.tblPr
    style.set("bandRow", "0")
    style.set("firstRow", "0")
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = CARD2 if (header and i == 0) else (RGBColor(0x33, 0x22, 0x15) if highlight == i else CARD)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame
            tf.text = ""
            r = tf.paragraphs[0].add_run()
            r.text = str(v)
            r.font.size = Pt(size)
            r.font.bold = header and i == 0
            r.font.color.rgb = GREY if (header and i == 0) else WHITE
            tf.paragraphs[0].alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
    return shp


def style_chart(ch, size=12):
    ch.font.size = Pt(size)
    ch.font.color.rgb = GREY
    ch.has_legend = False


# =================================================================== slides (talk order)
title_slide, end_slide = p.slides[0], p.slides[6]
title_slide.notes_slide.notes_text_frame.text = (
    "Luca opens. Chalk talk: interrupt us. Storyline v9 (2026-11-30): problem first, then the router built live, "
    "version by version, on the board and in the demo.")

# 2 — the provocation
s = new("Quote", "Please stop using Claude Opus 5.5 for everything", notes=(
    "Say it flat, pause, then go straight to the next slide as if the talk were over."))
s.placeholders[14].text = "LUCA BIANCHI · OLIVIER LEPLUS"
s.placeholders[15].text = "COM322"

# 3 — fake ending, then the animated "maybe, not so fast"
s = new("Thank you", notes=(
    "Fake ending: wait two seconds. Click once: '…maybe, not so fast.' fades in (entrance animation on click). "
    "Then: 'Let's see why you keep doing it.'"))
for idx, v in ((10, "Luca Bianchi"), (11, "AWS AI Hero"), (12, "Olivier Leplus"), (14, "Senior Developer Advocate, AWS")):
    s.placeholders[idx].text = v
for idx in (13, 15):
    s.placeholders[idx]._element.getparent().remove(s.placeholders[idx]._element)
maybe = text(s, 0.62, 5.55, 9.0, 0.9, "…maybe, not so fast.", size=40, bold=True, color=ORANGE, name="MaybeNotSoFast")
FAKE_THANKS = s

# 4 — agenda
s = new("Agenda", "Agenda", notes="Five parts. The router is built on the board while the demo runs each version.")
tf = s.placeholders[10].text_frame
items = [("Why we use frontier models for everything", "the flat tier habit"),
         ("Pay as you go without going bankrupt", "or staying on the flat tier"),
         ("Routing: the idea, the datasets, the method", "nine public datasets plus a mixed set"),
         ("How should we route?", "static first, then router v1 → v2 → v3 and a cascade, live"),
         ("Who judges the judge, and where you stop", "the point on the curve is yours to pick")]
for i, (a, b) in enumerate(items):
    pp = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    r = pp.add_run()
    r.text = a
    r.font.bold = True
    r2 = pp.add_run()
    r2.text = f": {b}"

# 5 — bias + flat tier (merged)
s = new("Title Only", "We use the biggest model for everything", notes=(
    "Merged problem + cause slide. The flat tier hides the price of a request, so model choice carries no cost "
    "signal: you pick the biggest one (maybe not Fable, but Opus). Board: b1-misconception (flat plan vs pay as you go). "
    "Ask: who here pays per token today? Who would notice if the bill doubled?"))
label(s, X0, 2.05, 6, "The flat tier")
for i, (price, sub) in enumerate((("$20", "per month"), ("$100", "per month"), ("$200", "per month"))):
    x = X0 + i * 2.1
    box(s, x, 2.45, 1.9, 1.55, CARD)
    text(s, x, 2.6, 1.9, 0.8, price, size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    text(s, x, 3.4, 1.9, 0.4, sub, size=12, color=GREY, align=PP_ALIGN.CENTER)
text(s, X0, 4.25, 6.1, 1.6, [
    [("Any model, same price. ", {"bold": True}), ("So you always pick the biggest one: maybe not Fable, but… Opus.", {})],
    [("“Always the best model” is a habit from flat plans, not a decision.", {"color": GREY})]], size=16)
box(s, 7.0, 2.45, 5.96, 3.4, CARD)
label(s, 7.25, 2.65, 5.5, "Same request, two ways to pay")
text(s, 7.25, 3.1, 5.5, 2.6, [
    [("Flat plan  ", {"bold": True, "color": GREY}), ("Opus = Luna, they feel like the same price", {})],
    [("Every token billed  ", {"bold": True, "color": GREY}), ("Opus ", {}), ("$4.40 / $22", {"color": ORANGE, "bold": True}),
     ("   Luna ", {}), ("$0.10 / $0.50", {"color": GREEN, "bold": True})],
    [("per 1M input / output tokens on Amazon Bedrock", {"size": 12, "color": MUTED})],
    [("This bill is about to knock on your door.", {"bold": True, "color": ORANGE, "size": 18})]], size=16)

# 6 — pay as you go
s = new("Title Only", "Pay as you go without going bankrupt", notes=(
    "Why you end up paying per token anyway. Keep the regulation point about requirements (where data is processed, "
    "under which contract), not about any provider being 'non-compliant'."))
card(s, X0, 2.1, 6.15, 3.9, "Agents and APIs in production", [
    "Service traffic, not a person at a keyboard: seat plans don't cover it.",
    "Every request, retry and tool call is a billed token.",
    "Your budget is now a per-request decision, made millions of times."])
card(s, 6.81, 2.1, 6.15, 3.9, "Regulated workloads", [
    "Data must be processed in a given region, under your cloud contract (residency, DPA, audit).",
    "Where a provider's direct plans don't meet those terms, you run the models through your cloud account.",
    "That account bills per token, by model."], accent=BLUE)

# 7 — stay on the flat tier: burn rate
s = new("Title Only", "What if I want to stay on the flat tier?", notes=(
    "Illustrative arithmetic, not a measurement. An agent re-sends the whole context on every turn, so input tokens "
    "grow with turns × context. The flat plan meters the same tokens, as a usage allowance: it fails as a rate limit "
    "instead of an invoice. Price: Opus 5.5 $4.40 per 1M input, demo/config.json (AWS Price List). Replace with a "
    "token count from a real session if you have one."))
label(s, X0, 2.05, 7, "Token burn of one agent session (illustrative)")
for i, (big, small) in enumerate((("50", "turns"), ("× 40k", "average context per turn"), ("= 2M", "input tokens per session"))):
    stat(s, X0 + i * 3.0, 2.45, 2.9, big, small, color=WHITE if i < 2 else ORANGE, size=48)
card(s, X0, 4.35, 8.6, 1.75, "The allowance is a budget too", [
    "A few long sessions a day and the weekly allowance is gone by Wednesday.",
    "On a flat plan it fails as a rate limit. On an API it arrives as an invoice."], head_size=18)
box(s, 9.2, 2.45, 3.76, 3.65, CARD2)
label(s, 9.45, 2.65, 3.3, "Same session, priced")
text(s, 9.45, 3.1, 3.3, 2.9, [[("Opus 5.5  ", {"color": GREY}), ("≈ $8.80", {"bold": True, "color": ORANGE, "size": 24})],
                              [("Luna  ", {"color": GREY}), ("≈ $0.20", {"bold": True, "color": GREEN, "size": 24})],
                              [("input tokens only, list price", {"size": 12, "color": MUTED})]], size=16)

# 8 — sub-agents
s = new("Title Only", "Agents firing sub-agents: the bill multiplies", notes=(
    "Illustrative. Tokens per task ≈ sub-agents × tool loops × context. Every node on Opus or GPT Sol and the product "
    "explodes; routing per call is where the saving compounds. Prices from demo/config.json."))
box(s, X0, 2.3, 2.4, 0.9, ORANGE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, X0, 2.45, 2.4, 0.6, "orchestrator", size=16, bold=True, color=RGBColor(0, 0, 0), align=PP_ALIGN.CENTER)
for i in range(5):
    y = 1.95 + i * 0.85
    box(s, 3.6, y, 2.0, 0.62, CARD2, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 3.6, y + 0.14, 2.0, 0.4, f"sub-agent {i + 1}", size=13, color=WHITE, align=PP_ALIGN.CENTER)
    ln = s.shapes.add_connector(1, Inches(X0 + 2.4), Inches(2.75), Inches(3.6), Inches(y + 0.31))
    ln.line.color.rgb = MUTED
text(s, 3.6, 6.25, 2.0, 0.3, "× 20 tool loops each", size=12, color=GREY, align=PP_ALIGN.CENTER)
stat(s, 6.3, 2.0, 3.2, "3M", "input tokens per task (5 × 20 × 30k)", color=WHITE, size=54)
stat(s, 6.3, 3.75, 3.2, "$13.20", "per task, everyone on Opus", color=ORANGE, size=44)
stat(s, 9.7, 3.75, 3.2, "$0.30", "per task, everyone on Luna", color=GREEN, size=44)
text(s, 6.3, 5.4, 6.6, 0.9, [[("× 1,000 tasks a day: ", {"bold": True}), ("$13,200 vs $300. ", {"color": ORANGE, "bold": True}),
                             ("Neither is the answer; the right model per call is.", {})]], size=16)

# 9 — the idea
s = new("Quote", "Route each request to the most efficient model that is still effective enough for it", notes=(
    "Board: b2-question (quality vs cost + latency curve). The question is a point on a curve, not one number."))
s.placeholders[14].text = "THE IDEA"
s.placeholders[15].text = "Efficient: cost and latency. Effective: measured quality."

# 10 — datasets
s = new("Title Only", "Nine public datasets, plus a mixed set", notes=(
    "All pinned to a Hub commit and sha256 (demo/data/build_*.py, docs/datasets/DATASETS-*.md). Dev from train/dev "
    "splits, held-out from test, zero overlap; held-out read once per frozen router. BigCodeBench: 297 of 300 held-out "
    "items (3 gold solutions need network). Mixed set: demo/DATASETS.md. All items pooled: demo/data/mixed_unified/."))
DS = [("ARC", "science multiple choice", "allenai/ai2_arc", "300"),
      ("SQuAD 2.0", "reading comprehension, incl. unanswerable", "rajpurkar/squad_v2", "300"),
      ("IFEval", "verifiable instructions", "google/IFEval", "300"),
      ("BigCodeBench", "Python with unit tests (v0.1.4)", "bigcode/bigcodebench", "297"),
      ("MMLU-Pro", "10-option knowledge", "TIGER-Lab/MMLU-Pro", "300"),
      ("BIG-Bench Hard", "multi-step reasoning", "suzgunmirac/BIG-Bench-Hard (GitHub)", "300"),
      ("DROP", "numeric reasoning over passages", "ucinlp/drop", "300"),
      ("CLINC150", "intents incl. out-of-scope", "clinc/clinc_oos (plus)", "300"),
      ("Banking77", "77 banking intents", "PolyAI/banking77", "300"),
      ("Mixed", "FAQ, contract extraction, math, out-of-scope", "Banking77 + CLINC + GSM8K + CUAD", "1,350")]
cw, gap = 2.36, 0.195
for k, (name, what, src, n) in enumerate(DS):
    r, c = divmod(k, 5)
    x, y = X0 + c * (cw + gap), 2.0 + r * 2.2
    fill = RGBColor(0x33, 0x22, 0x15) if name == "Mixed" else CARD
    box(s, x, y, cw, 2.0, fill)
    text(s, x + 0.15, y + 0.12, cw - 0.3, 0.4, name, size=17, bold=True, color=ORANGE if name == "Mixed" else WHITE)
    text(s, x + 0.15, y + 0.55, cw - 0.3, 0.6, what, size=12, color=WHITE)
    text(s, x + 0.15, y + 1.2, cw - 0.3, 0.4, src, size=10, color=GREY)
    text(s, x + 0.15, y + 1.58, cw - 0.3, 0.3, f"held-out {n}", size=11, bold=True, color=GREY)
text(s, X0, 6.45, W, 0.3, "Pinned commit + sha256 · dev from train, held-out from test, zero overlap · same generic prompt for every model",
     size=11, color=MUTED)

# 11 — the board (placeholder, nothing to say on the slide)
s = new("Blank", notes=(
    "Board placeholder: draw a message on the left, the models on the right, and leave the middle empty. "
    "Say nothing about the empty space yet; every router version is drawn into it."))
if s.shapes.title is not None:
    s.shapes.title._element.getparent().remove(s.shapes.title._element)
box(s, 1.0, 3.1, 2.4, 1.3, CARD2, line=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 1.0, 3.5, 2.4, 0.5, "request", size=22, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
for i, (m, cost, col) in enumerate((("Luna", "$", GREEN), ("Sonnet", "$$", WHITE), ("Opus", "$$$", ORANGE))):
    y = 1.6 + i * 1.6
    box(s, 9.6, y, 2.8, 1.15, CARD2, line=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 9.6, y + 0.3, 2.8, 0.5, f"{m}   {cost}", size=22, bold=True, color=col, align=PP_ALIGN.CENTER)

# 12 — the question
s = new("Quote", "The solution is a router. How should we route requests?", notes=(
    "A router is an if-statement. The hard part is knowing which branch is good enough: that's an eval problem."))
s.placeholders[14].text = "THE QUESTION"
s.placeholders[15].text = "Dev → freeze + hash → held-out once"

# 13 — section
s = new("Section Header", "Solution #1: route statically", notes=(
    "Static = one model per dataset, frozen on dev. The type is known, there is no classifier."))

# 14 — first run, Opus on everything
s = new("Title Only", "First run: Opus on every dataset", notes=(
    "Held-out, recorded always-Opus arm (Opus 5.5 medium), 2,697 items. Source: BENCHMARK.md, 'Pass rates, all four "
    "arms' and 'Held-out, nine datasets'. Mixed set: board b5 (Plan D held-out, 1,350 items, Opus judge)."))
demo_tag(s, 1)
cd = CategoryChartData()
cd.categories = ["ARC", "SQuAD", "IFEval", "BCB", "MMLU-Pro", "BBH", "DROP", "CLINC", "Bank77"]
cd.add_series("Opus 5.5 pass rate", (99.7, 88.0, 94.0, 92.9, 92.7, 98.3, 89.7, 96.7, 86.0))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(X0), Inches(2.0), Inches(8.4), Inches(4.4), cd)
ch = gf.chart
style_chart(ch)
pl = ch.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
pl.data_labels.number_format = '0.0'
pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.size = Pt(11)
pl.data_labels.font.color.rgb = WHITE
pl.series[0].format.fill.solid()
pl.series[0].format.fill.fore_color.rgb = ORANGE
va = ch.value_axis
va.minimum_scale, va.maximum_scale = 50, 100
va.has_major_gridlines = False
va.visible = False
ch.category_axis.tick_labels.font.color.rgb = GREY
ch.category_axis.format.line.color.rgb = MUTED
stat(s, 9.2, 2.1, 3.7, "93.1%", "mean pass rate, nine datasets", color=WHITE)
stat(s, 9.2, 3.65, 3.7, "$26.50", "for 2,697 answers", color=ORANGE)
text(s, 9.2, 5.25, 3.7, 1.0, [[("Mixed set: ", {"bold": True}), ("72.9% for $13.84 (1,350 answers)", {})]], size=14, color=GREY)

# 15 — static router
s = new("Title Only", "Static: one model per dataset", notes=(
    "Rule, pre-registered before held-out: per dataset, the cheapest of Luna / Sonnet / Opus whose dev150 pass rate is "
    "within 2.0 pp of the best dev pass rate. Frozen with a hash: demo/data/live/static.frozen.json. Held-out figures "
    "here replay the recorded answers of the chosen model on the same items (demo/data/live/plan.json, $0); the live "
    "run (demo/LIVE-RUNS.md) replaces them. Point: sometimes the best router is no router, and you only know from evals."))
demo_tag(s, 2)
rows = [["dataset", "frozen choice"], ["ARC", "Luna"], ["DROP", "Sonnet"], ["SQuAD · IFEval · BCB", "Opus"],
        ["MMLU-Pro · BBH", "Opus"], ["CLINC · Banking77", "Opus"]]
table(s, X0, 2.05, 5.2, rows, [3.4, 1.8], size=14, row_h=0.5)
stat(s, 6.2, 2.0, 3.3, "92.8%", "vs 93.1% always-Opus", color=WHITE)
stat(s, 9.6, 2.0, 3.3, "−8.8%", "answer cost ($24.17 vs $26.50)", color=ORANGE)
card(s, 6.2, 3.85, 6.76, 2.3, "Sometimes the best router is no router", [
    "Seven of nine datasets stay on Opus. ARC drops to Luna, DROP to Sonnet.",
    "You only know that from an eval set, and you still need a router to make the call, with a safety net."],
     head_size=18)
text(s, X0, 5.2, 5.2, 0.9, "Frozen on dev (within 2 pp of the best, cheapest wins) · held-out replayed from recorded answers · live run pending", size=11, color=MUTED)

# 16 — mixed traffic
s = new("Title Only", "Real traffic doesn't come labelled", notes=(
    "Plan D on the mixed held-out set (1,350 items, fresh answers, Opus judge on every answer), board b5-mixed. "
    "A fixed type→model table, but a Decider predicts the type: FAQ, reasoning, out-of-scope → Sonnet; extraction → "
    "Sonnet if the Decider is ≥ 0.90 confident, else Opus. The interval includes zero: a tie, not a win. "
    "Judging adds ≈ $10.7 per arm on top. Demo: cli.py run --config headline --rule opus."))
demo_tag(s, "2B")
rows = [["mixed held-out, 1,350", "quality", "answers $", "p50"],
        ["routed (Sonnet; Opus if extraction is unsure)", "74.1%", "$6.74", "3.2 s"],
        ["always Opus", "72.9%", "$13.84", "5.1 s"],
        ["always Sonnet", "72.7%", "$4.94", "2.7 s"]]
table(s, X0, 2.05, 8.2, rows, [4.6, 1.2, 1.2, 1.2], size=14, row_h=0.5, highlight=1)
stat(s, 9.0, 2.0, 3.9, "−51%", "answer cost vs Opus", color=ORANGE)
stat(s, 9.0, 3.6, 3.9, "+1.26 pp", "[−0.15, +2.59]: a tie", color=WHITE, size=40)
text(s, X0, 4.4, 8.2, 1.6, [[("A classifier picks the type first. ", {"bold": True}),
                            ("Its errors are part of the result: that is the first thing to unfold.", {})]], size=16)

# 17 — section
s = new("Section Header", "Building the router, one version at a time", notes=(
    "Board: bm-models then bv1, bv2, bv3. Same method every time (b3); only the rule changes. Held-out mean over the "
    "nine datasets, 2,697 items; BENCHMARK.md 'Held-out, nine datasets'."))

VERS = [
    ("Router v1: Luna or Opus, from 40 dev items", 3, "86.3%", "$13.20", "6.8 pp", "50.2%", "42.8%", "53.5 / 0 / 46.5",
     ["Per category, Opus only if it passed more than one more dev item than Luna.",
      "Never Sonnet. Frozen before any held-out answer."],
     "With 40 items it missed real Opus advantages, and saved half the cost.",
     "Board bv1-router. Freeze bfa56b9 / b7d1b9b, held-out 140c1b7. Live: live_run.py --router v1."),
    ("Router v2: same question, 150 dev items", 4, "91.4%", "$22.84", "1.7 pp", "13.8%", "17.7%", "24.0 / 0 / 76.0",
     ["Opus if it beats Luna by more than max(1, 5% of the category).",
      "More evidence: Opus wins almost everywhere."],
     "Quality back, saving mostly gone. ARC: all to Luna, 97.3% vs 99.7%, ~135× cheaper.",
     "Board bv2-router and b4-arc (ARC, gives up 2.33 pp [0.67, 4.33]). Freeze a9d5b8e, held-out 87c66e6. Demo: cli.py run --router v2."),
]
for title, step, acc, usd, gave, saved, p50, mix, rule, take, note in VERS:
    s = new("Title Only", title, notes=note + " Source: BENCHMARK.md.")
    demo_tag(s, step)
    stat(s, X0, 2.0, 3.0, acc, "mean pass rate", color=WHITE)
    stat(s, 3.5, 2.0, 3.0, usd, "answer cost, 2,697 items", color=ORANGE)
    stat(s, 6.6, 2.0, 3.0, f"−{gave}", "vs always-Opus", color=WHITE)
    stat(s, 9.7, 2.0, 3.2, f"{saved}", "cost saved vs Opus", color=GREEN)
    card(s, X0, 3.85, 6.15, 2.3, "The rule", rule, head_size=16)
    card(s, 6.81, 3.85, 6.15, 2.3, "What happened", [take, f"Mix Luna / Sonnet / Opus: {mix}%   ·   p50 saved {p50}"],
         head_size=16, accent=GREEN)

# 20 — v3
s = new("Title Only", "Router v3: a cost-per-point dial", notes=(
    "Board bv3-router. Pre-register 05c6181, freeze 42b2f8f, held-out ffe39d7. λ = USD per 1,000 answers per accuracy "
    "point, set on dev. L80 = L86 on gold. Demo: cli.py run (default L50 and L80). BENCHMARK.md 'Router v3'."))
demo_tag(s, 5)
card(s, X0, 2.05, 4.3, 4.1, "The rule", [
    "Adds Sonnet to the pool.",
    "Keep the cheapest model unless a pricier one buys accuracy at no more than λ per point.",
    "A human sets λ on dev; the config is hashed; held-out is read once."], head_size=16)
rows = [["held-out, 2,697", "λ", "accuracy", "$", "vs Opus", "saved", "L / S / O %"],
        ["v3 L50", "$1.00", "90.3%", "$14.93", "−2.8 pp", "43.7%", "24.5 / 34.0 / 41.5"],
        ["v3 L80", "$5.01", "92.5%", "$22.91", "−0.6 pp", "13.5%", "11.3 / 20.2 / 68.5"],
        ["v2 (for reference)", "—", "91.4%", "$22.84", "−1.7 pp", "13.8%", "24.0 / 0 / 76.0"]]
table(s, 4.9, 2.05, 8.06, rows, [1.75, 0.75, 1.0, 0.95, 1.0, 0.85, 1.76], size=13, row_h=0.5)
text(s, 4.9, 4.4, 8.06, 1.7, [[("L80 beats v2 by about 1.1 pp at nearly the same cost. ", {"bold": True}),
                               ("L50 is cheaper and less accurate than v2: not a better v2, a different point.", {})]], size=16)

# 21 — same method different curves
s = new("Title Only", "Same method, different curves", notes=(
    "Board b6. Router v3 gold, held-out once. Judge-only is not the headline here: the judge audit is POOR on SQuAD, "
    "IFEval, BigCodeBench, DROP. BENCHMARK.md 'Per dataset'."))
for i, (name, base, lines) in enumerate((
        ("SQuAD 2.0", "Luna 67.0 · Sonnet 77.0 · Opus 88.0", ["v3 L50–L86: 87.7%", "0.3 pp given up", "0.8% cost saved", "295 of 300 go to Opus"]),
        ("IFEval", "Luna 85.0 · Sonnet 87.7 · Opus 94.0", ["L50: 90.0%, −4.0 pp, 61.4% saved", "L80: 93.7%, −0.3 pp, 3.2% saved", "the dial is visible"]),
        ("BigCodeBench", "Luna 49.2 · Sonnet 66.7 · Opus 92.9", ["L50: 86.9%, −6.1 pp, 18.2% saved", "L60+: 92.9%, 0% saved", "cheaper only with a real gap"]))):
    x = X0 + i * 4.24
    box(s, x, 2.05, 4.1, 4.1, CARD)
    text(s, x + 0.2, 2.2, 3.7, 0.5, name, size=20, bold=True, color=WHITE)
    text(s, x + 0.2, 2.75, 3.7, 0.4, base, size=12, color=GREY)
    text(s, x + 0.2, 3.3, 3.7, 2.7, lines, size=15, color=WHITE)
text(s, X0, 6.3, W, 0.3, "Where routing pays depends on the task, and on the λ you set", size=13, color=ORANGE, bold=True)

# 22 — cascade
s = new("Title Only", "Keep deciding: the cascade", notes=(
    "docs/DESIGN-eval-driven-cascade.md, implemented in demo/live_cascade.py. Tier 1 GPT-6 Luna (none), check by "
    "DeepSeek V3.2 (another family; it sees request + answer, never the gold), τ1/τ2 tuned on pooled dev150 checks "
    "and frozen (data/live/cascade.frozen.json). Rule: lowest dev cost with dev accuracy ≥ always-Sonnet. "
    "BigCodeBench uses the same check, not the unit tests (they are the gold). Results come from the live run."))
demo_tag(s, 6)
steps = [("Luna", GREEN), ("check", GREY), ("Sonnet", WHITE), ("check", GREY), ("Opus", ORANGE)]
for i, (t, col) in enumerate(steps):
    x = X0 + i * 2.55
    box(s, x, 2.2, 2.1, 0.95, CARD2, line=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x, 2.45, 2.1, 0.5, t, size=20, bold=True, color=col, align=PP_ALIGN.CENTER)
    if i < 4:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.15), Inches(2.5), Inches(0.35), Inches(0.35))
        a.fill.solid()
        a.fill.fore_color.rgb = MUTED
        a.line.fill.background()
text(s, X0, 3.3, W, 0.4, "release when the check is confident (≥ τ) · escalate upward only · an empty or truncated answer escalates without a check",
     size=13, color=GREY)
card(s, X0, 3.95, 6.15, 2.2, "Why it can pay", ["Most requests never leave the cheapest model.",
                                                "The check is cheap and independent: another model family."], head_size=16)
card(s, 6.81, 3.95, 6.15, 2.2, "What it costs", ["Every request pays a check; escalated ones pay twice.",
                                                 "Checking is sequential: slower than one call. Live results: pending."],
     head_size=16, accent=RED)

# 23 — the scoreboard
s = new("Title Only", "Every version on one curve", notes=(
    "Held-out, nine datasets, 2,697 items; x = answer cost, y = unweighted mean pass rate. Always-arms, v1, v2, v3 "
    "from BENCHMARK.md; static from demo/data/live/plan.json (recorded answers). Cascade added after the live run."))
pts = [("Luna", 0.19, 73.9), ("Sonnet", 8.81, 86.3), ("Opus", 26.50, 93.1), ("v1", 13.20, 86.3), ("v2", 22.84, 91.4),
       ("v3 L50", 14.93, 90.3), ("v3 L80", 22.91, 92.5), ("static", 24.17, 92.8)]
xy = XyChartData()
for n, x, y in pts:
    xy.add_series(n).add_data_point(x, y)
gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, Inches(X0), Inches(2.0), Inches(9.0), Inches(4.5), xy)
ch = gf.chart
style_chart(ch)
for ser, (n, _, _) in zip(ch.plots[0].series, pts):
    ser.marker.style = 8
    ser.marker.size = 11
    col = ORANGE if n in ("v1", "v2", "v3 L50", "v3 L80", "static") else GREY
    ser.marker.format.fill.solid()
    ser.marker.format.fill.fore_color.rgb = col
    ser.marker.format.line.color.rgb = col
    ser.format.line.fill.background()
    pt = ser.points[0]
    pt.data_label.has_text_frame = True
    pt.data_label.text_frame.text = n
    pt.data_label.position = {"Opus": XL_LABEL_POSITION.LEFT, "v3 L80": XL_LABEL_POSITION.LEFT,
                              "static": XL_LABEL_POSITION.ABOVE, "v2": XL_LABEL_POSITION.BELOW}.get(n, XL_LABEL_POSITION.RIGHT)
    pt.data_label.font.size = Pt(12)
    pt.data_label.font.color.rgb = WHITE
va, ca = ch.value_axis, ch.category_axis
va.minimum_scale, va.maximum_scale = 70, 95
ca.minimum_scale, ca.maximum_scale = 0, 28
for ax in (va, ca):
    ax.has_major_gridlines = False
    ax.tick_labels.font.color.rgb = GREY
    ax.tick_labels.font.size = Pt(11)
    ax.format.line.color.rgb = MUTED
ca.tick_labels.number_format = '"$"0'
ca.tick_labels.number_format_is_linked = False
va.tick_labels.number_format = '0"%"'
va.tick_labels.number_format_is_linked = False
text(s, 9.7, 2.1, 3.26, 4.2, [[("Up and to the left is better.", {"bold": True})],
                              [("No point is free: each version is a trade you can read off the chart.", {})],
                              [("Cascade: added after the live run.", {"color": GREY, "size": 13})]], size=16)

# 24 — judge
s = new("Title Only", "Who judges the judge?", notes=(
    "Board d7b-judge. Two judges from different providers on the 360-item dev set: agree 86.3% (κ 0.69), out-of-scope "
    "only 63.4% (κ 0.27); OOS answers passed: Sol 49.9%, Opus 13.3%. Protocol (Luca, 30 Nov): if Opus and Sol agree, "
    "done; if they disagree, escalate to Astra and Fable, or to a human. Judging adds ≈ $10.7 per arm on the mixed run."))
box(s, X0, 2.05, 2.8, 1.0, CARD2, line=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, X0, 2.35, 2.8, 0.5, "Opus 5.5", size=20, bold=True, align=PP_ALIGN.CENTER)
box(s, 3.4, 2.05, 2.8, 1.0, CARD2, line=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 3.4, 2.35, 2.8, 0.5, "GPT-5.6 Sol", size=20, bold=True, align=PP_ALIGN.CENTER)
text(s, X0, 3.3, 5.8, 1.5, [[("agree → done", {"bold": True, "color": GREEN})],
                            [("disagree → Astra and Fable, or a human", {"bold": True, "color": ORANGE})]], size=18)
stat(s, 6.8, 2.0, 3.0, "86.3%", "agreement, κ 0.69", color=GREEN)
stat(s, 9.9, 2.0, 3.0, "63.4%", "on out-of-scope, κ 0.27", color=RED)
card(s, X0, 4.6, 6.15, 1.55, "Where judges disagree is where routing is hardest", ["Out-of-scope answers passed: Sol 49.9%, Opus 13.3%."],
     head_size=15, accent=WHITE)
card(s, 6.81, 4.6, 6.15, 1.55, "Judge cost counts in total cost", ["Mixed run: judging adds ≈ $10.7 per arm on top of the answers."],
     head_size=15, accent=RED)

# 25 — the question back to the room
s = new("Quote", "Is X% less quality acceptable for Y% less cost and latency? Where would you stop?", notes=(
    "Back to b2 and the room's answers. The numbers express the trade-off; whether it's acceptable is the user's call."))
s.placeholders[14].text = "A HUMAN PICKS THE POINT"
s.placeholders[15].text = "You choose the margin"

# 26 — takeaways
s = new("Title Only", "The router is easy; the eval is the hard part", notes=(
    "Board b10. Monday: turn on invocation logging, sample one request type, label it, validate one judge."))
TK = ["“Always the best model” is a flat-plan habit, not a decision",
      "Measure quality, cost and latency on your own tasks",
      "Tune on dev, freeze with a hash, test once on held-out",
      "The router puts the trade-off in front of you: a human picks the point",
      "Router, cascade, fallback: every switch passes an eval"]
for i, t in enumerate(TK):
    y = 2.3 + i * 0.78
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(X0), Inches(y), Inches(0.5), Inches(0.5))
    c.fill.solid()
    c.fill.fore_color.rgb = ORANGE
    c.line.fill.background()
    text(s, X0, y + 0.08, 0.5, 0.4, str(i + 1), size=16, bold=True, color=RGBColor(0, 0, 0), align=PP_ALIGN.CENTER)
    text(s, X0 + 0.75, y + 0.07, 11.5, 0.45, t, size=18, color=WHITE)
text(s, X0, 6.3, W, 0.3, "Monday: turn on invocation logging, sample one request type, label it, validate one judge", size=13, color=GREY)

end_slide.notes_slide.notes_text_frame.text = "Real ending. Repo and questions."

# =================================================================== order: keep title + end, drop old content slides
sld = p.slides._sldIdLst
ids = list(sld)
old_title, old_end = ids[0], ids[6]
old_mid = ids[1:6]
new_ids = ids[7:]
for e in old_mid:
    rid = e.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
    p.part.drop_rel(rid)
    sld.remove(e)
sld.remove(old_end)
sld.append(old_end)

# =================================================================== animation: fade "…maybe, not so fast." in on click
spid = maybe.shape_id
NS = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
timing = f'''<p:timing {NS}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst><p:par><p:cTn id="3" fill="hold">
<p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>
<p:childTnLst><p:par><p:cTn id="5" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="clickEffect">
<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:set><p:cBhvr><p:cTn id="6" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>
<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>
<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="7" dur="600"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>
</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>
<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
</p:childTnLst></p:cTn></p:par></p:tnLst><p:bldLst><p:bldP spid="{spid}" grpId="0"/></p:bldLst></p:timing>'''.replace("\n", "")
el = etree.fromstring(timing)
root = FAKE_THANKS._element
ext = root.find("{http://schemas.openxmlformats.org/presentationml/2006/main}extLst")
if ext is not None:
    ext.addprevious(el)
else:
    root.append(el)

_ = (copy, Emu)
p.save(OUT)
print("slides:", len(p.slides))
