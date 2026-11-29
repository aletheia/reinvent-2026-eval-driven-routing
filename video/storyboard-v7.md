# Storyboard v7 — video parts 1–10

COM322 · **Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy** · chalk-talk video
Follows `/workspace/com322-storytelling/STORYTELLING.md`. Mapped 1:1 onto `video/parts/part1.py`…`part10.py` on main (`2a911fb`). Those files still implement the old `script.md` / d1–d8 story; this file is the source for rewriting them on `talk/v3-alignment`. Do not change the talk title.

Format follows `script.md`: **LUCA** / **OLIVIER** are spoken; grey boxes are never read aloud.

> ✏️ **DRAW** · 🖥️ **SHOW** · ❓ **ROOM** · 🎬 **ACTION**

**Markers.** Black = structure. Green = quality. Red = cost. Blue = a human decision.

**Numbers.** Only measured held-out figures, with a source path. Never present estimates or simulations as results. Never say “guaranteed”. The catalog abstract’s “80%” is read as a quality floor: the router keeps at least 80% of the score of the best model we tested (Opus 5.5). Say quality as a share of Opus (93% to 100% on every held-out benchmark). Never claim a flat ~80% cost cut: the saving depends on the task (about 1% on SQuAD up to 95% on ARC with router v3, 51% on the mixed run). Don’t say “non-negotiable accuracy floor”.

**Video mapping (old → new).**

| Part file | Old (current `partN.py` / `script.md`) | New (this file / v8 boards) |
|---|---|---|
| `video/parts/part1.py` | Intro, hook, the problem (`d1`) | The misconception (`b1`) |
| `video/parts/part2.py` | The idea (`d2`) | The question: a curve (`b2`) |
| `video/parts/part3.py` | Evidence (`d3`) | The method (`b3`) |
| `video/parts/part4.py` | The floor (`d4`) | ARC (`b4`) |
| `video/parts/part5.py` | In-sample vs out of fold (`d5`) | Mixed held-out (`b5`) |
| `video/parts/part6.py` | Runtime route or cascade (`d6`) | Other datasets, router v3 (`b6`, redraw) |
| `video/parts/part7.py` | Live demo | Who judges the judge? (`d7b`, simplified) |
| `video/parts/part8.py` | AWS architecture (`d8`) | Auto-tuning, v1 → v2 → v3 (`b8`, update) |
| `video/parts/part9.py` | Day 90 (`d7`) | Bonus: cascade (`b9`) |
| `video/parts/part10.py` | Close (circled floor on d4) | Close (`b10`) |

Do not use `board/d1-problem` through `d8-aws-offline` (except live `d7b-judge` in Part 7). Timing below is the live 60-minute chalk talk, including 7 minutes of Q&A; the video can drop the Q&A hold in Part 10.

---

## Before the session

> 🎬 **ACTION** (both): pre-draw the official title **Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy**, the five column lines, and empty b6 frames. Write PARKING LOT on the flip chart.
>
> 🖥️ **SHOW**: intro slide with the official title unchanged, speaker names, QR to the repo. Laptop ready with `docs/benchmark/index.html` (no paid calls).

---

## Part 1 — The misconception (0:00–0:04)

**Video file:** `video/parts/part1.py` · **Title:** The misconception · **Board:** `board/b1-misconception.png` (column 1 top)

**On-screen numbers:** none. This part frames the habit; no results yet.

> 🎬 **ACTION**: Luca at the front, Olivier by the board.

**LUCA:** Good morning, and thanks for picking a chalk talk. I'm Luca.

**OLIVIER:** And I'm Olivier. I'm the one who'll be drawing, so apologies in advance for my handwriting.

**LUCA:** The title of this session is Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy. We are going to take that title seriously, including the second half. By the end of the hour you'll have seen a case where it holds, a case where we give up points, and a precise meaning: “without losing accuracy” is a tolerance you choose and measure, not a promise that every task matches the largest model.

**OLIVIER:** One rule: this is a chalk talk, so please interrupt us. If a question needs more time, we'll write it on the parking lot and come back to it at the end.

> ❓ **ROOM**: Luca asks the two questions on the board.

**LUCA:** Two quick questions. Who here pays per token today? And who would notice if that bill doubled?

> ✏️ **DRAW** (Olivier): board `b1`, left then right then the punchline.

**LUCA:** Here's why those questions matter. On a flat desktop plan, one monthly fee, Opus and Luna feel like the same price. “Always the best model” is free. The moment you pay as you go, every request has a price. “Always the best model” is a cost. That habit comes from flat plans. It is not a decision. Once every token is billed, tradeoffs matter, and a router starts to make sense. The real problem, which we'll come back to, is how you tune that router automatically.

> 🎬 **ACTION**: hand off to column 1 bottom.

---

## Part 2 — The question: a curve, not one number (0:04–0:09)

**Video file:** `video/parts/part2.py` · **Title:** The question: a curve, not one number · **Board:** `board/b2-question.png` (column 1 bottom)

**On-screen numbers:** none yet. The axes are quality versus cost and latency. Points get filled from Parts 4–6.

> ✏️ **DRAW** (Olivier): the curve, “always the largest” at the top right, one circled point, the question in green and red.

**OLIVIER:** If every request has a price, the question is not “which model is best?” It is this curve. Quality up, cost and latency across. Always picking the largest model sits up here. The question for you is: X percent less quality, for Y percent less cost and latency — is that acceptable?

**LUCA:** There is no single answer. It depends on the task, and on who pays. A human picks the point.

> ❓ **ROOM**: collect two or three tolerances. Write them in the margin.

**LUCA:** I'll keep those answers. You'll see a real point on the ARC board in a few minutes.

> 🎬 **ACTION**: move to column 2 top.

---

## Part 3 — The method (0:09–0:14)

**Video file:** `video/parts/part3.py` · **Title:** The method · **Board:** `board/b3-method.png` (column 2 top)

**On-screen numbers:** none as results. Footer labels only, from the measured run pools: small = GPT-6 Luna, medium = Sonnet 5.5, large = Opus 5.5, medium effort (`board/b3-method.png` footer; `WALKTHROUGH.md`, `ROUTER-V3.md`). Do not show Haiku as a measured tier (it was not in these run pools).

> ✏️ **DRAW** (Olivier): labelled task set, three tiers, measure, dev, freeze plus hash, held-out once, then the footer line.

**OLIVIER:** To put a real point on that curve, we need a method that does not fool us. We start from a public, pinned, labelled task set. We answer it with three tiers: a small model, Luna; a medium model, Sonnet; a large model, Opus. We measure quality, cost, and latency.

**OLIVIER:** Then we split. We tune the routing rule on the dev set only. We freeze the config, with a hash, before any test. And we run the held-out set once. Same generic prompt for every model. No per-task tuning. Every decision logged.

**LUCA:** If you tune on the numbers you report, you are performing, not measuring. We will not do that.

**OLIVIER:** One thing to keep in mind: the method stays the same for every dataset. The rule inside that freeze box changed three times — we call them router v1, v2, and v3. I'll show you why in Part 8. Same method, not always the same rule. When I show ARC, then a mixed run, then three more datasets, those are three different frozen rules, each tested once.

> 🎬 **ACTION**: move to column 2 bottom.

---

## Part 4 — ARC, router v2: the tradeoff on the table (0:14–0:20)

**Video file:** `video/parts/part4.py` · **Title:** ARC, router v2: the router puts the tradeoff in front of you · **Board:** `board/b4-arc.png` (column 2 bottom). This scene is **router v2** only. Do not put router v3 ARC figures on this board.

**On-screen numbers** (router v2, exact match, no judge, 40 dev items then frozen, 300 held-out items, run once). Sources: `WALKTHROUGH.md` §4; `RESULTS-arc.md`; `demo/data/arc/heldout_arc/result.arc_v2.json`. Board rounding in parentheses.

| Label on board | Accuracy | USD / answer | p50 | Source |
|---|---:|---:|---:|---|
| routed = Luna (300/300 to Luna) | 97.33% (board 97.3%; 292/300) | $0.000031 | 0.55 s | as above |
| always Opus 5.5 | 99.67% (board 99.7%; 299/300) | $0.004176 | 2.2 s | as above |
| always Sonnet 5.5 | 100% (300/300) | $0.001746 | 1.5 s | as above |

Spoken comparison: routed − Opus **−2.33 pp [−4.33, −0.67]**, −99.25% answer cost, −74.6% p50; about 135× cost and about 4× latency. Do not mix with router v3 on ARC (97.7%, 2.0 pp below Opus, 95.3% cost saved — `BENCHMARK.md`). Caveat on the board: ARC is at the ceiling (Sonnet 300/300, Opus 299/300).

> ✏️ **DRAW** (Olivier): the three-row table, label **routed = Luna**, then the +2.3 pp / 135× / 4× line, then the blue box, then the ceiling caveat.

**OLIVIER:** First held-out result: AI2 ARC, 300 items, run once. Multiple choice, exact-match scoring, no judge. The rule was tuned on 40 dev items, then frozen. And the frozen rule sent every one of the 300 held-out items to Luna.

**OLIVIER:** Routed equals Luna: 97.3 percent, 292 out of 300, at three thousandths of a cent per answer, half a second. Always Opus: 99.7 percent, 299 out of 300, at about four tenths of a cent, 2.2 seconds. Always Sonnet actually hits 100 percent here. Opus over Luna is 2.3 points, for about 135 times the cost, and about 4 times the latency. The gap, minus 2.33 points, interval minus 4.33 to minus 0.67, is real. It is not noise.

**LUCA:** Look at the blue box. The router does not decide for you. It puts the tradeoff on the table. This is a task at the ceiling for the strong models, so it can show the tradeoff, not a routing win.

> ❓ **ROOM**: return to the Part 2 answers.

**LUCA:** You told me what you would accept. Here the gap is about 2.3 points, and it is significant. Is this acceptable on a multiple-choice exam? I'm not going to answer that for you.

> 🎬 **ACTION**: move to column 3 top.

---

## Part 5 — Mixed tasks: a tie at about half the answer cost (0:20–0:26)

**Video file:** `video/parts/part5.py` · **Title:** Mixed tasks: a tie at about half the answer cost · **Board:** `board/b5-mixed.png` (column 3 top)

**On-screen numbers** (Plan D, `heldout_v2`, 1,350 items, run once, Opus 5.5 judge). Sources: `WALKTHROUGH.md` §4; `demo/data/generic/heldout_v2.headline.result.json`.

| Label on board | Accuracy | Answers USD | p50 | Source |
|---|---:|---:|---:|---|
| routed (Sonnet; Opus for unsure extraction; 1,096 + 254) | 74.1% (1001/1350) | $6.74 | 3.2 s | as above |
| always Opus 5.5 | 72.9% (984/1350) | $13.84 | 5.1 s | as above |
| always Sonnet 5.5 | 72.7% (982/1350) | $4.94 | 2.7 s | as above |

Spoken comparison: routed − Opus **+1.26 pp [−0.15, +2.59]** (board +1.3 pp) at **−51% answer cost**, −36% p50. Routed − Sonnet +1.41 pp [0.00, +2.89] at +36% answer cost; small edge all from extraction (+9.0 pp). Footer: judging adds ≈ $10.7 per arm; 254 of 1,350 went to Opus. Say clearly this is a quality tie (the CI includes zero), not a win, and a different frozen rule than ARC (no Luna in the routed mix).

> ✏️ **DRAW** (Olivier): the three-row table, then the boxed routed-vs-Opus line, then routed-vs-Sonnet and the tie sentence.

**OLIVIER:** Different task, different frozen rule, same method. A fresh mixed held-out set, 1,350 items, run once. Every answer judged by Opus 5.5. Here routed means Sonnet, plus Opus when extraction is unsure. 254 of the 1,350 went to Opus. There is no Luna in this mix.

**OLIVIER:** Routed: 74.1 percent, 6 dollars 74 in answer cost, 3.2 seconds. Always Opus: 72.9 percent, 13 dollars 84, 5.1 seconds. Always Sonnet: 72.7 percent, 4 dollars 94, 2.7 seconds. Routed versus Opus is plus 1.3 points, interval minus 0.15 to plus 2.59, at 51 percent lower answer cost and 36 percent lower latency. That interval includes zero, so this is a tie on quality, not a claim that routed is better. Versus Sonnet we have a small edge, plus 1.4 points, and it all comes from extraction.

**LUCA:** On this mix, the title holds on the point estimate: no accuracy loss, about half the answer cost. Judging, by the way, adds about 10 dollars 70 per arm on top. That is not inside the 51 percent.

> ❓ **ROOM**: “On this mix, would you take the routed arm?”

> 🎬 **ACTION**: move to column 3 bottom; start filling the empty b6 frames.

---

## Part 6 — Three more task sets: same method, different curves (0:26–0:33)

**Video file:** `video/parts/part6.py` · **Title:** Three more task sets: same method, different curves · **Board:** redraw of `board/b6-pending.png` (column 3 bottom). Drop “pending runs / no numbers yet.” Optional laptop: `docs/benchmark/index.html`.

**On-screen numbers.** Always-arm pass rates: `RESULTS-more-datasets.md` (always-arm columns also in `BENCHMARK.md`). Router v3 gold source, held out once: `BENCHMARK.md` (Against Opus) and `docs/benchmark/index.html`. Do not put the older v2 routed figures (SQuAD 80.7, IFEval 88.0, BigCodeBench 88.9) on this board. Headline gold, not judge-only: the audit flags all three as POOR (`BENCHMARK.md`, Judge versus ground truth).

Always-arm quality:

| Dataset | n | Luna | Sonnet | Opus |
|---|---:|---:|---:|---:|
| SQuAD 2.0 | 300 | 67.0% | 77.0% | 88.0% |
| IFEval | 300 | 85.0% | 87.7% | 94.0% |
| BigCodeBench (instruct, v0.1.4) | 297 | 49.2% | 66.7% | 92.9% |

Router v3, gold:

| Dataset | Point | Routed | vs Opus (95% CI) | Cost saved vs Opus |
|---|---|---:|---|---|
| SQuAD 2.0 | L50 through L80=L86 (same policy) | 87.7% (83.5–90.9) | +0.3 pp (0.0, +1.0) | +0.8% |
| IFEval | L50 | 90.0% (86.1–92.9) | +4.0 pp (+1.0, +7.3) | +61.4% |
| IFEval | L80=L86 | 93.7% (90.3–95.9) | +0.3 pp (0.0, +1.0) | +3.2% |
| BigCodeBench | L50 | 86.9% (82.6–90.2) | +6.1 pp (+3.4, +9.1) | +18.2% |
| BigCodeBench | L60 through L80=L86 | 92.9% (89.4–95.3) | 0.0 pp | 0.0% (always Opus) |

Layout: keep the three quality versus cost+latency axes. Mark always-Luna, always-Sonnet, always-Opus, then the v3 gold points (SQuAD: one point; IFEval: L50 and L80; BigCodeBench: L50 and L60=Opus). Footer: “v3 λ rule, gold source, held-out once. Where routing pays depends on the task — and on the λ you set.”

> 🖥️ **SHOW** (optional): the benchmark page for the other six datasets; do not try to draw all nine.

> ✏️ **DRAW** (Olivier): fill the three frames as above.

**OLIVIER:** Same method, a third frozen rule: router v3. I'll explain the dial in Part 8. For now, three more held-out task sets, gold labels, run once. Look at the shapes, not just the percentages.

**OLIVIER:** SQuAD 2.0. Always-Opus is 88 percent. The v3 rule stays with Opus: 87.7 percent, three tenths of a point, and it saves almost nothing — eight tenths of a percent. On this task, routing barely pays.

**OLIVIER:** IFEval. Here the dial is visible. At a cheap setting, L50, routed is 90 percent against Opus at 94, a significant 4-point gap, and you save 61 percent. Tighten the setting to L80, and you almost tie Opus — 93.7 versus 94 — and the saving shrinks to 3 percent.

**OLIVIER:** BigCodeBench, 297 scorable items. Always-Opus is 92.9 percent, and the cheap models are far below. At L50, routed is 86.9 percent: you give up 6.1 points, interval 3.4 to 9.1, to save 18 percent. From L60, the rule sends everything to Opus. You tie at 92.9, and you save nothing. Coding only gets cheaper if you accept the gap.

**LUCA:** Two tasks, then three more: the curve changes with the task. A human still picks the point.

> ❓ **ROOM**: “On code, would you take L50’s 18 percent saving for 6 points? On IFEval, which setting would you freeze?”

> 🎬 **ACTION**: move to column 4 top.

---

## Part 7 — Who judges the judge? (0:33–0:38)

**Video file:** `video/parts/part7.py` · **Title:** Who judges the judge? What does judging cost? · **Board:** `board/d7b-judge.png` (column 4 top), simplified. This is no longer the live-demo part.

**On-screen numbers** (keep agreement and cost; strip leftover routing detail — Decider @0.98, Nova Micro — for the redraw). Sources: figures as drawn on `board/d7b-judge.png` (caption: dev, 360 requests). Mixed-run judge add-on: `WALKTHROUGH.md` §4 and `b5` footer.

| On screen | Figure | Source |
|---|---|---|
| Two judges agree (overall) | 86.3%, kappa 0.69 | `board/d7b-judge.png` |
| Agree, out-of-scope only | 63.4%, kappa 0.27 | same |
| OOS answers passed | Sol 49.9% · Opus 13.3% | same |
| Judge cost | total = $ answers + $ judging | same |
| Mixed-run judging add-on | ≈ $10.7 per arm | `WALKTHROUGH.md` §4 |

> ✏️ **DRAW** (Olivier): two judge boxes, agreement, OOS disagreement, the red cost box. Do not spend time on the old Decider diagram.

**OLIVIER:** Two of those curves, and the mixed run, depend on a judge. So who judges the judge, and what does judging cost?

**OLIVIER:** We had two judges score the same answers, on a 360-request dev set. Overall they agree 86.3 percent of the time, kappa 0.69. On out-of-scope only, agreement falls to 63.4 percent, kappa 0.27. One judge passed 49.9 percent of those out-of-scope answers; the other passed 13.3. Where they disagree is where the routing errors are.

**LUCA:** And judge dollars count. Total cost is what you pay for answers plus what you pay for judging. On the mixed run, judging added about 10 dollars 70 per arm — almost as much as some of the answer bills. If you only count the answers, you are not looking at the real bill.

> ❓ **ROOM**: “If the two judges disagree on out-of-scope, whose verdict would you ship?”

> 🎬 **ACTION**: move to column 4 bottom.

---

## Part 8 — Auto-tuning: how v1 and v2 led to v3 (0:38–0:46)

**Video file:** `video/parts/part8.py` · **Title:** The real problem: tuning the router automatically · **Board:** update of `board/b8-tuning.png` (column 4 bottom) with a compact v1 → v2 → v3 strip. This is no longer an AWS architecture part.

**On-screen numbers** (same 2,697 held-out items; unweighted mean accuracy, summed answer cost). Sources: `BENCHMARK.md` (Held-out, nine datasets); `docs/benchmark/index.html` (“How we got to v3”); method in `ROUTER-V2.md`, `ROUTER-V3.md`. Keep “what hurt” from the current board, including ARC concept questions: dev 16/16, held-out 8 misses (`board/b8-tuning.png`).

| Router | Dev | Rule | Mean accuracy | Answer cost | vs Opus | Mix L / S / O |
|---|---|---|---:|---:|---|---|
| v1 | 40 items | Luna or Opus; Opus if it beats Luna by more than 1 dev item | 86.3% | $13.20 | 6.8 pp below, 50.2% cheaper | 53.5 / 0 / 46.5% |
| v2 | 150 items | Luna or Opus; margin max(1, 5% of the category) | 91.4% | $22.84 | 1.7 pp below, 13.8% cheaper | 24.0 / 0 / 76.0% |
| v3 gold L50 | 150 items | Luna, Sonnet or Opus; λ = $1 per point per 1,000 answers | 90.3% | $14.93 | 2.8 pp below, 43.7% cheaper | 24.5 / 34.0 / 41.5% |
| v3 gold L80=L86 | 150 items | same pool; λ ≈ $5.01 | 92.5% | $22.91 | 0.6 pp below, 13.5% cheaper | 11.3 / 20.2 / 68.5% |

> ✏️ **DRAW** (Olivier): the freeze pipeline, then the four-row evolution table, then “what worked / what hurt,” then the open question.

**OLIVIER:** The router is an if-statement. The hard part is choosing its rule from data without fooling yourself. We did that three times.

**OLIVIER:** Version 1, 40 dev items, Luna or Opus, a simple margin: is Opus better by more than one item? On 2,697 held-out items it was 6.8 points below Opus and 50 percent cheaper. It saved a lot, and it missed real advantages.

**OLIVIER:** Version 2 asked the same question with 150 dev items and a tighter margin. Quality came back: only 1.7 points below Opus. But 76 percent of items went to Opus, and the saving shrank to 13.8 percent. The rule was still asking “is Opus better?”, not “is it worth the price?”

**OLIVIER:** Version 3 adds Sonnet as a middle option, and it replaces the margin with a cost-per-point dial, lambda, that a human sets in advance. Cheapest model, unless a pricier one buys points at no more than lambda. At L50, mean accuracy 90.3 percent, 2.8 points below Opus, 43.7 percent cheaper. At L80, 92.5 percent, six tenths of a point below, 13.5 percent cheaper. That is the same dial you just saw on IFEval and BigCodeBench.

**LUCA:** What hurt along the way is worth saying out loud. A fixed 90 percent floor — no model reached it. Picks made in-sample lost 1.9 to 2.9 points out of fold. The judge changes the pick. And dev can miss a failure mode: on ARC, concept questions were 16 out of 16 on dev, and all 8 held-out misses were in that category. We did not retune on that. How much dev data before you trust a rule is still an open question. Re-tune when a model, a price, or the traffic changes.

> ❓ **ROOM**: “If you had to freeze one operating point tonight, L50 or L80?”

> 🎬 **ACTION**: move to column 5 top.

---

## Part 9 — Bonus: decide once, keep deciding, stay up (0:46–0:50)

**Video file:** `video/parts/part9.py` · **Title:** Decide once, keep deciding, stay up · **Board:** `board/b9-cascade.png` (column 5 top)

**On-screen numbers:** none. The board already says “a design + an open question, no results.” `WALKTHROUGH.md` notes the cascade design has not been run as a paid experiment. Do not present estimates as results. Do not use a product name for the cascade; say “coding-agent cascades.”

> ✏️ **DRAW** (Olivier): the three rows, then the red box, then the open question.

**OLIVIER:** One last pattern, as a bonus and a design, not a result. Three ways to switch.

**OLIVIER:** Decide once: a router. Before the call, from measured quality, one tier, one answer. That's everything we measured today.

**OLIVIER:** Keep deciding: a cascade, as in coding-agent cascades. Start small, run an independent check, escalate upward only, and hand off the progress so far.

**OLIVIER:** Stay up: a gateway fallback. Primary fails or times out, traffic goes to a backup. That switch is for availability, not for quality.

**LUCA:** Every one of those switches still has to pass an eval. The open question, which we have not measured, is: when does checking cost less than it saves?

> ❓ **ROOM** (short): “Where in your stack do you already cascade or fail over? Has that switch been evaluated like a model?”

> 🎬 **ACTION**: move to column 5 bottom.

---

## Part 10 — Close (0:50–0:53, then Q&A to 1:00)

**Video file:** `video/parts/part10.py` · **Title:** Close: takeaways · **Board:** `board/b10-close.png` (column 5 bottom). Do not go back to the old floor board.

**On-screen numbers:** none new. Spoken callbacks only, already sourced in Parts 4–8: mixed run −51% answer cost at a quality tie (`WALKTHROUGH.md` §4); ARC −2.33 pp [−4.33, −0.67] (`RESULTS-arc.md`); v3 as the dial (`BENCHMARK.md`).

> ✏️ **DRAW** (Luca, or Olivier with Luca speaking): the two-line thesis, then the five takeaways, then the Monday line.

**LUCA:** A router is an if-statement. Knowing which branch is good enough is an eval problem.

**LUCA:** Five lines I want you to photograph. One: “Always the best model” is a flat-plan habit, not a decision. Two: measure quality, cost, and latency on your own tasks. Three: tune on dev, freeze, test once on held-out. Four: the router puts the tradeoff in front of you; a human picks the point. Five: router, cascade, fallback — every switch passes an eval.

**OLIVIER:** And on Monday: turn on invocation logging, sample one request type, label it, and validate one judge.

**LUCA:** We did not change the title of this session. “Cut costs without losing accuracy” means within a tolerance you choose and measure. On the mixed run, we tied Opus on quality, within the interval, at about half the answer cost. On ARC, with router v2, we give up 2.33 points, interval 0.67 to 4.33, versus the best model we tested, Opus 5.5, and we told you. You pick the point.

**LUCA:** Everything we drew today is behind this QR code. Let's go back to the parking lot first.

> 🖥️ **SHOW**: resources / QR. Then parking-lot questions, then open Q&A until time. If someone asks for a guarantee, repeat the mixed-run interval and the ARC interval, and let them pick the operating point. If someone asks about spend, defer to the ledger (walkthrough text still cites $228.36 after ARC; the post-merge working total is about $299.16).

---

## Timing cheat sheet

| Clock | Part | Board | Speaking | If late |
|---|---|---|---|---|
| 0:00 | 1 Misconception | b1 | Luca (Olivier draws) | Cut greeting, keep the habit |
| 0:04 | 2 The question | b2 | Olivier + Luca | — |
| 0:09 | 3 Method | b3 | Olivier | Keep freeze + hash; tease v1–v3 in one line |
| 0:14 | 4 ARC | b4 | Olivier + Luca | **Never cut** |
| 0:20 | 5 Mixed | b5 | Olivier + Luca | **Never cut** |
| 0:26 | 6 Other datasets (v3) | b6 redraw | Olivier | Keep three frames; laptop for the rest |
| 0:33 | 7 Judge | d7b simplified | Olivier + Luca | Keep agreement + judge cost |
| 0:38 | 8 Auto-tuning v1→v2→v3 | b8 update | Olivier + Luca | **Never cut**; shrink “what hurt” if needed |
| 0:46 | 9 Bonus cascade | b9 | Olivier | **Cut first** (design only) |
| 0:50 | 10 Close | b10 | Luca + Olivier | **Never cut** the five lines |
| 0:53 | Q&A | parking lot | both | To 1:00; omit in the video if needed |

Live total: 60 minutes. Video may end on the QR / Monday line without the Q&A hold.
