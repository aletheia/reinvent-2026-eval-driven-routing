# COM322 storytelling

**Talk title (do not change):** Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy

AWS re:Invent 2026 · chalk talk · Level 300 · Wednesday 2 December 2026 · 60 minutes.

This document follows the agreed 10-step board sequence. Numbers are measured held-out figures only, with source paths in the repo (main @ `2a911fb`, merge of PR #15). Nothing here is simulated, estimated, or guaranteed.

---

## One-line thesis

A router is an if-statement; evals let you choose a point on the cost/quality curve, freeze the rule, and measure whether you cut cost without leaving the accuracy tolerance you set.

---

## Audience and format

- **Who:** Level 300 builders (catalog: 300 — Advanced) who ship LLM features and pay per token.
- **Format:** 60-minute interactive chalk talk, 88 seats, one physical whiteboard in five columns, plus a laptop for the demo and the benchmark page.
- **Boards:** v8 sequence on `board/` (`b1`–`b6`, `d7b-judge`, `b8`–`b10`). Draw in talk order; keep earlier `d1`–`d8` off the live board (they are a different story).
- **Presenter stance:** vendor-independent; Luca is an AWS AI Hero. Report measured tradeoffs in the open and let the room judge. No client stories, no product pitch, no “guaranteed” outcomes.

---

## Narrative arc

Timing below sums to 60 minutes, including 7 minutes of Q&A. Interaction is written into the beats, not left to leftover time.

### Beat 1 — The misconception (4 min)

- **Purpose:** Name the habit before showing any router, so later tradeoffs have a reason to exist.
- **Key message:** “Always the best model” is a habit from flat-rate desktop plans, not a decision; once every token is billed, cost, quality and latency trade against each other, and a router starts to make sense.
- **Board:** `board/b1-misconception.png` (column 1 top).
- **Measured evidence:** none yet — this beat is the frame, not a result. Model names on the board (Opus, Luna) are the pool used later, not a claim about prices in this beat.
- **Audience interaction:** Ask: “Who here pays per token today? Who would notice if the bill doubled?” Keep a show of hands; it comes back on the ARC board.
- **Transition:** “If every request has a price, the question is no longer ‘which model is best?’ — it is ‘which point on a curve is acceptable?’”
- **Timing:** 4 min.

### Beat 2 — The audience question (5 min)

- **Purpose:** Turn the habit into a decision the room owns: a curve, not a single number.
- **Key message:** There is no single right model; a human picks a point — X percent less quality for Y percent less cost and latency — and that point depends on the task and on who pays.
- **Board:** `board/b2-question.png` (column 1 bottom).
- **Measured evidence:** none yet. The curve is the question; the points are filled from beats 4–6.
- **Audience interaction:** Ask two or three people for a tolerance (“Would you give up 2 points of accuracy to cut cost by 100×? By half?”). Write a couple of answers in the margin and tell them they will see a real point on ARC.
- **Transition:** “To put a real point on that curve, we need a method that does not fool us: tune on dev, freeze, and test once on held-out.”
- **Timing:** 5 min.

### Beat 3 — The method (5 min)

- **Purpose:** Show the experimental method that stays fixed for every dataset, and tease that the *rule* inside the freeze step evolved.
- **Key message:** Tune a generic router on a dev set, freeze the config with a hash before testing, and run the held-out set once — same prompts, no per-task tuning, every decision logged.
- **Board:** `board/b3-method.png` (column 2 top).
- **Measured evidence (method, not a quality claim):**
  - The loop itself: labelled task set → candidate tiers → measure quality, cost, latency → tune on dev → freeze config + hash → held-out once. Drawn on `board/b3-method.png`; also `WALKTHROUGH.md` (Plan D and ARC) and `ROUTER-V3.md`.
  - Tiers actually used in the measured runs: small = GPT-6 Luna, medium = Sonnet 5.5, large = Opus 5.5 (medium effort). Footer of `board/b3-method.png`. (The box that also says “Haiku” is leftover; Haiku was not in these run pools.)
  - **Tease, not a table yet:** the rule behind “tune the rule here” changed three times — v1, v2, then v3 — and beat 8 will show why. Do not spend this beat on the comparison; just say the method stayed the same while the rule did not. Sources for the later table: `BENCHMARK.md` (Router v3 held-out summary and the v1/v2 comparison) and `docs/benchmark/index.html` (“How we got to v3”).
- **Audience interaction:** Confirm the room would not retune on the test set. One sentence: “If we tune on the numbers we report, we are performing, not measuring.”
- **Transition:** “First held-out result: a task at the ceiling, where the rule sent everything to the cheap model. We will report the gap in the open.”
- **Timing:** 5 min.

### Beat 4 — ARC: put the tradeoff on the table (6 min)

- **Purpose:** Give the room a real, slightly uncomfortable point on the beat-2 curve, and refuse to spin it.
- **Key message:** On ARC the frozen rule sent all 300 held-out items to Luna: 97.33% vs Opus 99.67%, a significant gap, at about 135× lower answer cost and about 4× lower latency — the router does not decide for you; it puts that tradeoff on the table.
- **Board:** `board/b4-arc.png` (column 2 bottom). Keep the label **routed = Luna**.
- **Measured evidence** (router v2, exact-match, no judge; 40 dev items then frozen; 300 held-out items, run once):

  | Arm | Accuracy | USD / answer | p50 |
  |---|---:|---:|---:|
  | routed v2 (300/300 to Luna) | 97.33% (292/300) | $0.000031 | 0.55 s |
  | always-Opus 5.5 | 99.67% (299/300) | $0.004176 | 2.2 s |
  | always-Sonnet 5.5 | 100% (300/300) | $0.001746 | 1.5 s |

  Routed − Opus: **−2.33 pp [−4.33, −0.67]**, −99.25% answer cost, −74.6% p50 latency. Sources: `WALKTHROUGH.md` §4; `RESULTS-arc.md`; `demo/data/arc/heldout_arc/result.arc_v2.json`. Board rounding is 97.3% / 99.7% / +2.3 pp.

  Caveat, already on the board: ARC is at the ceiling for the strong models. This is a cost/accuracy tradeoff, not a routing win.

  Do not mix these figures with router v3 on ARC (v3 gold, all frozen λ: 97.7%, 2.0 pp below Opus, 95.3% cost saved — `BENCHMARK.md`, Against Opus). This beat is the v2 “everything to Luna” result.

- **Audience interaction:** Return to the beat-2 answers: “You said X. Here the gap is about 2.3 points, and it is not noise. Is this acceptable on a multiple-choice exam?” Let the room split. Do not resolve it for them.
- **Transition:** “ARC is one task at the ceiling. What happens on a mixed bag of real request types?”
- **Timing:** 6 min.

### Beat 5 — Mixed held-out: a tie at about half the answer cost (6 min)

- **Purpose:** Show a case where the title’s promise holds on the point estimate: no accuracy loss, about half the answer cost.
- **Key message:** On a fresh 1,350-item mixed held-out set, the routed arm (Sonnet, plus Opus for unsure extraction) matched Opus on quality and cut answer cost by 51%.
- **Board:** `board/b5-mixed.png` (column 3 top). Keep the routed mix visible: Sonnet; Opus for unsure extraction (254 of 1,350 went to Opus).
- **Measured evidence** (Plan D, `heldout_v2`, run once, Opus 5.5 judge on every answer):

  | Arm | Accuracy | Answers USD | p50 |
  |---|---:|---:|---:|
  | routed (1,096 Sonnet + 254 Opus) | 74.1% (1001/1350) | $6.74 | 3.2 s |
  | always-Opus 5.5 | 72.9% (984/1350) | $13.84 | 5.1 s |
  | always-Sonnet 5.5 | 72.7% (982/1350) | $4.94 | 2.7 s |

  Routed − Opus: **+1.26 pp [−0.15, +2.59]** at **−51% answer cost** and −36% p50. The CI includes zero, so this is a tie on quality, not a claim that routed is better. Routed − Sonnet: +1.41 pp [0.00, +2.89] at +36% answer cost; the small edge is from extraction (+9.0 pp). Judging adds about $10.7 per arm on top and is not in the “answer cost” saving. Sources: `WALKTHROUGH.md` §4; `demo/data/generic/heldout_v2.headline.result.json`.

  Say clearly: this is a different router and a different task mix than ARC (no Luna in the routed mix here). Same method, not the same rule.

- **Audience interaction:** “On this mix, would you take the routed arm?” Then: “Notice the CI still allows a small loss. We are not claiming a win — we are claiming we did not lose, within the interval.”
- **Transition:** “Two tasks, two shapes. Does routing pay on other datasets — and can we turn the tradeoff with a dial?”
- **Timing:** 6 min.

### Beat 6 — Other datasets: where routing pays depends on the task (7 min)

- **Purpose:** Fill the three empty frames and show that the same v3 method produces different curves; the human’s λ (cost per accuracy point) is the dial.
- **Key message:** Router v3, tuned on dev and frozen, does not always save money and does not always give up points — SQuAD barely moves off Opus, IFEval’s saving depends on λ, and BigCodeBench only saves if you accept a real gap.
- **Board:** `board/b6-pending.png` today, still labelled “pending runs / no numbers yet”. Redraw before the talk (see layout below). Optional: flash `docs/benchmark/index.html` on the laptop for the other six datasets.
- **Measured evidence** — always-arm pass rates from the same cached held-out answers (`RESULTS-more-datasets.md`; always-arm columns also in `BENCHMARK.md`). Router v3 gold source, held out once, from `BENCHMARK.md` (Against Opus) and `docs/benchmark/index.html`.

  Always-arm quality (not a v3 result by itself):

  | Dataset | n | Luna | Sonnet | Opus |
  |---|---:|---:|---:|---:|
  | SQuAD 2.0 | 300 | 67.0% | 77.0% | 88.0% |
  | IFEval | 300 | 85.0% | 87.7% | 94.0% |
  | BigCodeBench (instruct, v0.1.4) | 297 | 49.2% | 66.7% | 92.9% |

  Router v3, gold λ points (pass rate; points given up vs Opus [95% CI]; cost saved vs Opus):

  | Dataset | Point | Routed | vs Opus | Cost saved vs Opus |
  |---|---|---:|---|---|
  | SQuAD 2.0 | L50 through L80=L86 (same policy) | 87.7% (83.5–90.9) | +0.3 pp (0.0, +1.0) | +0.8% |
  | IFEval | L50 | 90.0% (86.1–92.9) | +4.0 pp (+1.0, +7.3) | +61.4% |
  | IFEval | L80=L86 | 93.7% (90.3–95.9) | +0.3 pp (0.0, +1.0) | +3.2% |
  | BigCodeBench | L50 | 86.9% (82.6–90.2) | +6.1 pp (+3.4, +9.1) | +18.2% |
  | BigCodeBench | L60 through L80=L86 | 92.9% (89.4–95.3) | 0.0 pp | 0.0% (always Opus) |

  How to say it, one sentence each:
  - **SQuAD:** the rule stays with Opus; you keep 87.7% vs 88.0% and save almost nothing (0.8%).
  - **IFEval:** λ is visible — L50 saves 61% for a significant 4.0 pp gap; tighten to L80 and you almost tie Opus (93.7% vs 94.0%) with only a 3.2% saving.
  - **BigCodeBench:** L50 gives up a real 6.1 pp to save 18%; from L60 the rule sends everything to Opus (92.9%, no saving). Coding only gets cheaper if you accept the gap.

  Headline these three on gold, not on the Decider-as-judge variant: the judge audit flags SQuAD, IFEval and BigCodeBench as POOR (`BENCHMARK.md`, Judge versus ground truth).

  **Proposed layout** (keep the three quality vs cost+latency axes already drawn):
  1. Retitle to “Three more task sets: same method, different curves.” Drop “pending runs / no numbers yet.”
  2. In each frame, mark always-Luna, always-Sonnet, always-Opus, then the v3 gold points (SQuAD: one point; IFEval: L50 and L80; BigCodeBench: L50 and L60=Opus).
  3. Footer: “v3 λ rule, gold source, held-out once. Where routing pays depends on the task — and on the λ you set.” One line: judge-only is not the headline here (POOR audit).
  4. Do not put all nine datasets on the chalk board; point to `docs/benchmark/index.html` for the rest.

  Do not use the older v2 routed figures in `RESULTS-more-datasets.md` (SQuAD 80.7%, IFEval 88.0%, BigCodeBench 88.9%) as if they were v3.

- **Audience interaction:** “On code, would you take L50’s 18% saving for 6 points? On IFEval, which λ would you freeze?” Reuse the beat-2 habit: a human picks the point.
- **Transition:** “Two of these curves, and the mixed run, depend on a judge. So who judges the judge — and what does judging cost?”
- **Timing:** 7 min.

### Beat 7 — Who judges the judge? (5 min)

- **Purpose:** Make evaluation itself a first-class cost and a source of disagreement, not a footnote.
- **Key message:** The judge is part of the system: two judges do not always agree, disagreement concentrates where routing is hardest, and judge dollars count in total cost.
- **Board:** `board/d7b-judge.png` (column 4 top; still titled Drawing 7b). The live board is this one, not old `d7-day90`.
- **Measured evidence:** figures as drawn on `board/d7b-judge.png` (caption: dev, 360 requests): two judges agree 86.3% (kappa 0.69) overall, but only 63.4% (kappa 0.27) on out-of-scope; OOS pass rates Sol 49.9% vs Opus 13.3%; “judge cost counts, total = $ answers + $ judging.” On the mixed run, judging added about $10.7 per arm (`WALKTHROUGH.md` §4; board `b5` footer). Prefer the judge-agreement and judge-cost lines; the Decider diagram, “Sonnet medium @0.98,” and “Nova Micro dropped” are leftover from an earlier routing story and should be stripped or parked so this beat stays about judging.
- **Audience interaction:** “If the two judges disagree on out-of-scope, whose verdict would you ship?” Then: “If judging costs almost as much as answering, what do you log in production?”
- **Transition:** “The router was the easy if-statement. The hard part is choosing its rule from data without fooling yourself — and that is why the rule went through three versions.”
- **Timing:** 5 min.

### Beat 8 — Auto-tuning, and how v1 and v2 led to v3 (8 min)

- **Purpose:** This is the real problem the talk is about, and the place to show the router’s evolution: v1 and v2 are steps toward v3, not discarded sideshows.
- **Key message:** The hard part is tuning the rule automatically from dev data, freezing it, and only then testing; v1 saved a lot and missed quality, v2 recovered quality and spent the saving, v3 adds a middle model and a cost-per-point dial a human sets in advance.
- **Board:** `board/b8-tuning.png` (column 4 bottom) as drawn today still describes a “0.98 × Opus” quality target and a 90% floor that hurt — true lessons, but not yet the v1→v2→v3 story. Redraw or add a compact evolution strip (proposed below). Keep “what hurt” (in-sample picks, judge changes the pick, dev can miss a failure mode: ARC concept questions dev 16/16, held-out 8 misses).
- **Measured evidence** — same 2,697 held-out items, unweighted mean accuracy and summed answer cost; `BENCHMARK.md` (Held-out, nine datasets) and `docs/benchmark/index.html` (“How we got to v3”). Method sources: `ROUTER-V2.md`, `ROUTER-V3.md`.

  | Router | Dev | Pool and rule | Mean accuracy | Answer cost | vs Opus | Mix L / S / O |
  |---|---|---|---:|---:|---|---|
  | v1 | 40 items | Luna or Opus; a category goes to Opus if Opus beats Luna by more than 1 dev item | 86.3% | $13.20 | 6.8 pp below, 50.2% cheaper | 53.5 / 0 / 46.5% |
  | v2 | 150 items | Luna or Opus; margin max(1, 5% of the category) | 91.4% | $22.84 | 1.7 pp below, 13.8% cheaper | 24.0 / 0 / 76.0% |
  | v3 gold L50 | 150 items | Luna, Sonnet or Opus; λ = $1 per point per 1,000 answers | 90.3% | $14.93 | 2.8 pp below, 43.7% cheaper | 24.5 / 34.0 / 41.5% |
  | v3 gold L80=L86 | 150 items | same pool; λ ≈ $5.01 (and ∞ is the same gold policy) | 92.5% | $22.91 | 0.6 pp below, 13.5% cheaper | 11.3 / 20.2 / 68.5% |

  The story in three lines:
  1. **v1** asked “is Opus better on dev?” With 40 items it missed real advantages (and saved 50%).
  2. **v2** asked the same question with more evidence: Opus was better almost everywhere, 76% of items went to Opus, and the saving shrank to 13.8%.
  3. **v3** adds Sonnet and replaces the margin with λ: cheapest model unless a pricier one buys points at no more than λ. The human sets λ on dev, the config is hashed, held-out runs once.

  Open question already on the board: how much dev data before you trust a rule? Re-tune when a model, a price, or the traffic changes.

- **Audience interaction:** “If you had to freeze one operating point tonight, L50 or L80?” Point back to their IFEval / BigCodeBench answers.
- **Transition:** “One last pattern, as a bonus and a design, not a result: sometimes you decide once, sometimes you keep deciding, and sometimes you only care about staying up.”
- **Timing:** 8 min.

### Beat 9 — Bonus: decide once, keep deciding, stay up (4 min)

- **Purpose:** Widen the pattern without overselling a design that has not been run as an experiment.
- **Key message:** A router decides once, a cascade keeps deciding and escalates upward only, a gateway fallback stays up — and every switch still has to pass an eval.
- **Board:** `board/b9-cascade.png` (column 5 top). The board already says “a design + an open question, no results.” Keep it that way. Say “coding-agent cascades,” not a product name.
- **Measured evidence:** none — do not present estimates as results. `WALKTHROUGH.md` notes the cascade design has never been run on paid inference. Open question on the board: when does checking cost less than it saves?
- **Audience interaction:** “Where in your stack do you already cascade or fail over? Has that switch ever been evaluated like a model?”
- **Transition:** “Five takeaways, and one thing to do on Monday.”
- **Timing:** 4 min.

### Beat 10 — Close (3 min)

- **Purpose:** Land the thesis in five lines the room can photograph, and send them away with one concrete next step.
- **Key message:** A router is an if-statement; knowing which branch is good enough is an eval problem — so measure, freeze, and let a human pick the point.
- **Board:** `board/b10-close.png` (column 5 bottom).
- **Measured evidence:** none new; the five lines recap beats 1–9. Optional spoken callback (not new claims): mixed run −51% answer cost at a quality tie (`WALKTHROUGH.md` §4); ARC’s 2.33 pp gap reported openly (`RESULTS-arc.md`); v3 as the dial (`BENCHMARK.md`).
- **Audience interaction:** Photograph the close board. Monday line already at the bottom: turn on invocation logging, sample one request type, label it, validate one judge.
- **Transition:** “Questions.”
- **Timing:** 3 min.

### Q&A (7 min)

Park off-board questions on the flip-chart parking lot. If asked about spend, defer to the ledger Genio is reconciling (walkthrough text still cites $228.36 after ARC; the post-merge working total is about $299.16). If asked for a guarantee that routing will not lose accuracy, go to the Title check: it depends on the tolerance you set and on the task.

---

## Timing (60 minutes)

| Beat | Board | Minutes |
|---|---|---:|
| 1 Misconception | b1 | 4 |
| 2 Audience question | b2 | 5 |
| 3 Method | b3 | 5 |
| 4 ARC | b4 | 6 |
| 5 Mixed held-out | b5 | 6 |
| 6 Other datasets (v3) | b6 (redraw) | 7 |
| 7 Judge | d7b | 5 |
| 8 Auto-tuning (v1→v2→v3) | b8 (update) | 8 |
| 9 Bonus cascade | b9 | 4 |
| 10 Close | b10 | 3 |
| Q&A | parking lot | 7 |
| **Total** |  | **60** |

If a beat overruns, cut from beat 9 first (design only), then shorten the v1/v2 table to three spoken lines and leave the numbers on the board.

---

## Title check

Official title, unchanged: **Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy**.

The title is a promise with two halves. The talk has to be honest about both.

**Where the evidence supports it**

- **Mixed held-out (Plan D, 1,350 items).** Routed 74.1% vs Opus 72.9% vs Sonnet 72.7%, with routed − Opus +1.26 pp [−0.15, +2.59] and **−51% answer cost** (`WALKTHROUGH.md` §4; `demo/data/generic/heldout_v2.headline.result.json`). On the point estimate there is no accuracy loss, and the interval is consistent with a tie. This is the cleanest on-title result in the deck.
- **Router v3, tighter λ, nine datasets.** Gold L80=L86 sits 0.6 pp below always-Opus on the unweighted mean, at 13.5% lower answer cost (`BENCHMARK.md`, Held-out, nine datasets). On some tasks the title holds almost tightly: SQuAD 87.7% vs 88.0% (0.3 pp, CI touches 0); BigCodeBench from L60 ties Opus at 92.9% (but then there is no cost saving); IFEval at L80 is 93.7% vs 94.0%.
- **The “eval-driven” half is supported throughout:** tune on dev, freeze with a hash, test once on held-out, same generic prompts (`board/b3-method.png`, `ROUTER-V3.md`, `WALKTHROUGH.md`).

**Where the evidence does not support a blanket reading**

- **ARC (router v2, 300 items).** Routed = Luna at 97.33% vs Opus 99.67%: **−2.33 pp [−4.33, −0.67]**, a significant loss, in exchange for about 135× lower answer cost and about 4× lower latency (`RESULTS-arc.md`, `WALKTHROUGH.md` §4). If “without losing accuracy” means “no significant gap vs the largest model,” ARC does not support the title.
- **Router v3 at a cheap λ is the same kind of trade, not a free lunch.** Gold L50 is 2.8 pp below Opus on the nine-dataset mean, with 43.7% cost saved. IFEval L50 gives up 4.0 pp [1.0, 7.3] to save 61%. BigCodeBench L50 gives up 6.1 pp [3.4, 9.1] to save 18% (`BENCHMARK.md`, Against Opus). These are measured losses at a chosen operating point, not title-shaped wins.

**How the story frames that, without changing the title**

- “Without losing accuracy” does not mean “always matches the largest model on every task.” It means **within a tolerance you choose and measure** — a quality target or a λ — then freeze, and report the held-out gap in the open.
- Beats 2 and 4 exist so the room, not the speaker, decides whether ARC’s 2.3 pp gap is acceptable. The board line to protect: “the router does not decide for you; it puts the tradeoff on the table.”
- Beats 5 and 6 show both sides of the title on measured data: a mixed-task tie at half the answer cost, and other datasets where you either stay with the expensive model or you knowingly give up points.
- Beat 8 is the punchline under the title: eval-driven routing is how you *choose* that point (v1→v2→v3), not a promise that every point will hold accuracy.
- Never say the title is guaranteed. If a questioner presses, repeat the mixed-run interval and the ARC interval, and let them pick the operating point.

**Catalog abstract (do not repeat on stage).** The live event-catalog abstract, copied in the 29 Sep talk brief (`operations/personal-branding/talks/20261202 - AWS-reInvent/talk-brief.md`, and `com322.json`), still says a “non-negotiable accuracy floor” and “approximately 80% cost reduction at maintained accuracy,” plus an immediate reference architecture. That is not the measured story in this document. The official title in the catalog is correct and must not change. On stage, use the mixed-run tie at −51% answer cost, the open ARC gap, and the v3 “it depends on the task” curves — not the 80% / floor language.

---

## Board implications (for the redraw before 2 December)

1. Fill `b6`; it is the only board still empty, and it is now the v3 proof that “it depends on the task.”
2. On `b3` and when speaking, say **same method, not always the same rule** — ARC (v2, all Luna), mixed (Plan D, Sonnet+Opus), and b6 (v3 λ) must not be heard as one router.
3. Use `b8` (and a short tease on `b3`) for the v1→v2→v3 evolution, with the table in beat 8.
4. Keep official wording of the title unchanged everywhere it is printed; the board-plan short header “Eval-Driven LLM Routing” is a space constraint, not a rename.
