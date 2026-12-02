"""The talk's sequence (talk/STORYTELLING.md, v9, slides 14-26) as data for the web demo.

Each step: the drawing(s) from board/svg, the talk's wording for its components, the live-run router keys whose recorded
figures belong to it, and how to simulate it. Figures themselves are never written here: the page reads them from the
recorded live run (summary.json) and from the replay, so they cannot drift from the files.
"""
from __future__ import annotations

BOARDS = ("a0-empty", "a1-baseline", "a2-static", "a3-plan-d", "a4-v1", "a5-v2", "a6-v3", "a7-cascade", "a8-loop",
          "bv1-router", "bv2-router", "bv3-router", "b9-cascade", "b4-arc", "b5-mixed", "bc-curve")

# Said before any result (bar-raiser): the tolerance or the price of accuracy that defines the rule.
CAVEATS = [
    "State the tolerance or lambda before the result: every router here is judged against Opus, and a gap inside the interval is a tie, not a win.",
    "v1, v2 and v3 read the same held-out items; v3 was designed after seeing v2's result. Treat the comparison between versions as descriptive.",
    "Figures are recorded held-out figures. The v3+ panel is a simulation on the same items and is never a held-out result.",
    "Answer cost excludes judging, except where a row says the judges' cost is included. Savings depend on the traffic mix.",
    "Agreement between judges is not correctness. GSM8K is likely contaminated and is not used.",
]

STEPS = [  # n is the "DEMO · STEP n" on the slide and slide is the deck's slide number (talk/COM322-talk.pptx); Plan D (step 3, slide 21) is shown on the slides only
    {"id": "baseline", "n": 1, "slide": "15", "title": "Use only frontier: everything to Opus", "boards": ["a1-baseline"], "router": None, "live": [],
     "tolerance": "Nothing to tolerate: this is the reference every other row is compared with.",
     "say": "The habit, measured: every request to the largest model. Everything after is compared with this.",
     "parts": [["Path", "Request, then Opus. No classifier, no rule."], ["Result", "93.1% for $26.50 over 2,697 held-out answers (Opus 5.5 medium)."],
               ["Mixed set", "72.9% for $13.84 over 1,350 answers. The habit, at full price."]],
     "sim": "Nothing to route: every other step is read against this row."},
    {"id": "static", "n": 2, "slide": "17", "title": "Route statically: one model for everything", "boards": ["a2-static"], "router": "static", "live": ["static"],
     "tolerance": "Pick the model whose accuracy on a representative sample you accept. It needs a sample of your traffic, not every message in advance.",
     "say": "Pick one model for everything, from an eval on a representative sample. Answer the sample with all three, pick one, freeze it with a hash. Which one you freeze is your point on the curve.",
     "parts": [["Always Luna", "73.9% for $0.19: 19.2 pp below Opus, 99% cheaper."], ["Always Sonnet", "86.3% for $8.81: 6.8 pp below Opus, 67% cheaper."],
               ["Always Opus", "93.1% for $26.50: the baseline."], ["Mixed set", "Sonnet ties Opus, 72.7% against 72.9%, at 64% lower cost."],
               ["Per dataset (slide 20)", "92.5% at 8.8% lower cost: ARC to Luna, DROP to Sonnet, the rest to Opus. Only possible with hindsight. The replay in this demo uses this per-dataset pick."]],
     "sim": "The Test tab replays the per-dataset pick from slide 20."},
    {"id": "v1", "n": 4, "slide": "25", "title": "Router v1: Luna or Opus, from 40 dev items", "boards": ["a4-v1", "bv1-router"], "router": "v1", "live": ["v1"],
     "tolerance": "Per category, Opus only if on dev it passed more than one more item than Luna. Never Sonnet. 40 dev items per dataset, frozen before any held-out answer.",
     "say": "Routing on task type. A small local model, the Decider, labels what kind of task each request is, with a confidence. The task types were written from 40 dev prompts, before any answer was looked at. A frozen table sends each task type to Luna or to Opus.",
     "parts": [["Decider", "A small local model. It writes no text. Input: the request text, the frozen task-type definitions and a fixed question. Output: a task type and a confidence."],
               ["Never enters", "Dataset name, gold label, reference answer, session data, any model's answer."],
               ["Rule", "Luna or Opus per category, from the dev counts. A label outside the table goes to Opus."],
               ["Frozen", "Definitions, table and router hash, before the held-out read."],
               ["What happened", "86.3% for $13.06: the same accuracy as static Sonnet at 48% more cost. 40 dev items picked the wrong model."]],
     "sim": "Test v1 on one request, or on a whole dataset."},
    {"id": "v2", "n": 5, "slide": "27", "title": "Router v2: same question, 150 dev items", "boards": ["a5-v2", "bv2-router", "b4-arc"], "router": "v2", "live": ["v2"],
     "tolerance": "Opus if it beats Luna by more than the larger of one item and 5% of the category. 150 dev items per dataset.",
     "say": "Routing on message classes found by evaluation. The classes were derived from 150 dev items together with how each model scored on them, so a class groups messages the models handle alike. Same rule shape, more evidence, and Opus wins almost everywhere: close to Opus quality, but only 14.1% cheaper. ARC shows what is left behind.",
     "parts": [["Decider", "Same question as v1; it now labels the message class, whose definitions were derived from 150 dev items and how each model scored on them."], ["Rule", "Luna or Opus per category, with the margin above. Never Sonnet."],
               ["Frozen", "Definitions, table and hash before the Decider labelled any held-out item."],
               ["ARC", "All 300 ARC items go to Luna: 97.3% against 99.7%, about 140 times cheaper. The gap is 2.33 pp [0.67, 4.33]: not noise."]],
     "sim": "Test v2 on one request, or on a whole dataset."},
    {"id": "v3", "n": 6, "slide": "29", "title": "Router v3: you set the price of accuracy", "boards": ["a6-v3", "bv3-router"], "router": "v3", "live": ["v3_L50", "v3_L80"],
     "tolerance": "λ is the dollars per 1,000 answers you accept to pay for one more accuracy point. A human sets λ on dev, the configuration is hashed, held-out is read once.",
     "say": "Sonnet joins the pool. Keep the cheapest model unless a pricier one buys accuracy at no more than λ per point. Each λ freezes a different router.",
     "parts": [["Decider", "As v2: the same message classes from dev evaluations, the same question, inputs and outputs."], ["Rule", "Per category, the cheapest model unless a pricier one buys accuracy at no more than λ per point. Fewer than 5 dev items in a category: the dataset-level choice."],
               ["Against v2", "L50 is 1.5 pp lower at 35% less cost. L80 is 0.7 pp higher at the same cost."], ["What happened", "Neither is better. They are two points, and you pick one."]],
     "sim": "Test v3 on one request or a whole dataset; set the dial position in the Results tab."},
    {"id": "cascade", "n": 7, "slide": "32", "title": "Router v4: cascade", "menu": "Router v4: cascade", "boards": ["a7-cascade", "b9-cascade"], "router": None, "live": ["cascade"],
     "tolerance": "Lowest dev cost with dev accuracy at least that of always-Sonnet.",
     "say": "Luna answers first. A check releases the answer when it is confident (≥ τ), otherwise the request escalates to Sonnet, then to Opus. Upward only.",
     "parts": [["Check", "DeepSeek V3.2, another model family, chosen on dev150. It sees the request and the answer, never the gold. An empty or truncated answer escalates without a check."],
               ["Thresholds", "τ1 0.90 and τ2 0.95, frozen with a hash."], ["Cost", "Every request pays a check; escalated ones pay twice. Checking is sequential: slower than one call."],
               ["What happened", "85.3% for $10.12: 7.8 pp below Opus at 61.8% less. It sits below static Sonnet on the curve. Weak spot: BigCodeBench 61.6%, because the check does not run the unit tests."]],
     "sim": "No per-request replay: the cascade decides at run time. Its recorded run is in the figures."},
    {"id": "loop", "n": 8, "slide": "34", "title": "Close the loop with the eval set", "boards": ["a8-loop"], "router": None, "live": ["cascade_online", "v3_online"],
     "tolerance": "A: re-tune on a trigger, check once on sealed held-out. B: τ and categories move from judged answers.",
     "say": "A is the method, offline, closed on the eval set. B is the measured online variant. The loop moves quality by less than half a point, and judging costs more than the answers.",
     "parts": [["A, offline", "Judged production samples grow the eval set. On a trigger (new items, new model or price, drift) τ and λ are re-tuned, frozen with the parent hash and checked once on sealed held-out. Held-out never feeds back."],
               ["B, online", "Opus and Sol judge every answer. Agree: a learning signal. Disagree: Astra or Fable, or a human. Cascade: τ moves ±0.05 per dataset. v3: a failing category moves one model up, never down."],
               ["What happened", "Online v3 90.6% against 90.2% offline L50; online cascade 85.0% against 85.3%. Judging every answer adds about $26 per 2,697 items, more than the answers."],
               ["v3+ (simulation)", "Not in the talk. A ladder that also moves down, from one sampled judge, replayed on cached answers. It explains the mechanism; it is not B and not a held-out result."]],
     "sim": "The recorded run B is below. The v3+ simulation is in its own tab."},
    {"id": "scoreboard", "n": None, "slide": "35", "title": "No version wins: you pick the point", "boards": ["bc-curve"], "router": None, "live": ["static", "v1", "v2", "v3_L50", "v3_L80", "cascade", "cascade_online", "v3_online"],
     "tolerance": "Up and to the right is better: the cost axis is reversed.",
     "say": "Static Sonnet beats v1 and the cascade. v3 L50 and L80 are two points on the line, not one winner. Per-dataset hindsight is not reachable live.",
     "parts": [["How to read", "Compare each row with always-Opus (93.1%, $26.50) on both columns, with the tolerance you set first."]],
     "sim": "All versions tab: every version on one chart."},
]
