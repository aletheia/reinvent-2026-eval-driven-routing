# COM322 – Discussion notes on evaluation

Why the evaluation is designed the way it is. These notes keep the reasoning behind [DECISIONS.md](DECISIONS.md),
because the same questions will come from the bar raisers and from the audience. Times are Europe/Rome.

> Numbers marked **SIMULATED** come from the simulator on `feat/dynamic-router` with a fake judge.
> They are not results and must not go on a slide.

## 2026-10-31

### 1. The judge's cost belongs inside the router's cost
- The dynamic router learns only from answers the judge scores. Every judgement costs money.
- **SIMULATED** on the test order: the dynamic router spent **$1.92 on judgements and $1.48 on answers**.
  If real numbers confirm this, the claim "dynamic balancing saves money" does not hold with this judge.
- Consequences:
  1. The judge's price is fixed before the run and stored in the repo with its source (`demo/PRICING.md`).
     A missing price blocks the run.
  2. Every strategy pays for its own judgements. The static router pays for calibration once.
  3. Charts show answer cost and judge cost separately.
  4. Judge share and window size are tuned on the dev set by minimising **total** cost under the quality floor,
     not by how fast the threshold moves.
- Likely audience question: *"How much of the saving does the judge eat?"* The slide must answer it with a number.

### 2. The quality floor is not reachable with the current threshold cap
- **SIMULATED** on the dev set: none of the 144 configurations reached the 90% floor.
  Best: 75.8% quality for $2.35, judging 30% of requests, reacting to the GSM8K burst after 35 requests.
  Reference: always Opus 5.5 = 94.4% for $3.89; always Nova Micro = 71.4% for $0.01.
- Cause: the threshold cap at 0.70 keeps too much traffic on Nova Micro, and without Opus on GSM8K a 90% floor
  cannot be met.
- Options on the table: raise the cap, set a cap per request type (Tech-e-lla's recommendation), or present the floor
  as a target the router approaches.
- On stage the floor is **never** called "guaranteed".

### 3. The judge must not share a family with the candidates
- A judge tends to favour answers from its own model family. With an Anthropic judge, the quality of the Opus branch
  would be inflated exactly in the comparison that goes on the slide.
- Decision: the reference judge is GPT-5.6 Sol via Bedrock, unrelated to both Opus 5.5 and Nova Micro.
- The CUAD agreement check against human annotations still runs before the full run.
- GPT-5.6 Sol's $4 / $20 per million tokens is a promotional price valid at least until 21 Nov 2026; re-check it after.

### 4. The Decider cannot be its own judge
- The Decider classifies a request **before** any answer exists. It cannot tell whether an answer is correct.
- If the router learned from the Decider, it would learn from its own predictions. When the Decider wrongly calls a
  request easy, it would also wrongly accept the cheap model's answer, so the error never surfaces and the threshold
  never moves. Only a judge whose errors are independent of the Decider can make the dynamic router work.
- An L300 audience will spot this loop, so the talk should name it explicitly.

### 5. A cheap second judge for learning, GPT-5.6 Sol for grading
- Proposal accepted by Luca: a second small model, distinct from the Decider, gives the router its learning signal.
  It can run locally next to the Decider, at near-zero cost. GPT-5.6 Sol gives only the final score and checks the
  small judge.
- Conditions (Tech-e-lla):
  1. **It sees the answer**, not just the question. A classifier of the same shape as the Decider is not a judge.
  2. **Different base** from the Decider (preferably another model family). Same base or same data means the same
     mistakes, and the loop of section 4 quietly reopens.
  3. **Agreement measured per request type** against GPT-5.6 Sol and the labels on a sample. The agreement rate goes
     on the slide. Below a threshold fixed in advance (e.g. 85%), the dynamic router is not used for that type,
     and the talk says so.
- If agreement holds, judging cost collapses and the cost-saving claim stands again. It is honest only if it holds.

### 6. Using the Decider as a filter has a blind spot
- The Decider may choose which answers go to the judge (the least confident ones). The score itself stays independent.
- Blind spot: errors made **with confidence** are never judged. That is exactly the stage scenario: a GSM8K burst
  confidently classified as easy and sent to Nova Micro. Nobody judges it, so the threshold does not rise.
- Fix: a fixed share of random judgements (~5%) on top of the filtered ones, with each judgement weighted by the
  inverse of its probability of being drawn when computing quality.
- Test: simulate a burst of hard requests confidently classified as easy. If the threshold does not move, the filter
  is removed.

### 7. Three honest ways to tell the story
1. **Cheap judge for learning**, expensive judge for grading and for validating the cheap one. Closest to production.
2. **Fewer judgements** (5–10%), accepting slower reaction, and saying so.
3. **Change the message**: the dynamic router is not about saving money but about holding up under traffic shifts;
   its evaluation cost is the price of that safety. Weaker story, but true.

Option 1 is the current plan. The run decides which story the data supports.

### 8. Real run on Bedrock (branch `feat/dynamic-router`, 2026-10-31 17:25–18:10)
These numbers are **real**: model answers from Bedrock (hero-main, us-east-1), scored by GPT-5.6 Sol. The
sequential strategy curves are **replays** of those cached answers in the fixed order of decision 10, so they cost $0
and are reproducible (`demo/DYNAMIC_ROUTER.md`). Nothing here is on a slide yet; slide numbers are unchanged.

**Spend.** $27.23 in total, against a recomputed estimate of $55.14 and a stop at ~$65. Source: `demo/PRICING.md`
and `demo/data/spend_ledger.jsonl`, where every call's cost comes from its token usage.
| step | $ |
|---|---|
| smoke (1 Opus 5.5 + 2 Ministral calls) | 0.002 |
| GPT-5.6 Sol vs CUAD annotations (100 calls) | 0.36 |
| dev benchmark (720 answers + 720 Sol votes) | 5.61 |
| held-out benchmark (2,700 + 2,700) | 20.96 |
| learning judge, dev + held-out (3,420 verdicts) | 0.28 |

About $0.2 of the held-out spend was lost on answers that were never cached: I restarted the run once to add workers.

**Settings checks.**
- Opus 5.5 accepts calls without `temperature`, with maxTokens 2000. The smoke answer had 55 output tokens and no
  visible thinking overhead.
- GPT-5.6 Sol agreed with the CUAD annotations on **100/100** constructed answers (kappa 1.0, 95% CI 96–100%).

**Learning judge (proposed, pending Luca): Ministral 3 14B** (`mistral.ministral-3-14b-instruct`, $0.20 / $0.20 per 1M).
- It is from the Mistral family: unrelated to the Decider (Qwen), Nova Micro, Opus and Sol.
- It is on-demand in us-east-1 on hero-main.
- It cost **$0.000083 per verdict, ~1/32 of Sol's $0.00265** on held-out.
- Its weights are open (Apache-2.0), so the same model can later run on Luca's Mac through `learning_judge.backend =
  openai_compat`.
- It sees question and answer, never the reference (Tech-e-lla condition 1). Runner-up: Gemma 3 12B.

**Agreement per request type.** Agreement is measured against Sol and against label-derived gold.
- Gold exists only for GSM8K (final number) and CUAD (annotated clause quoted). Banking77 and CLINC labels are intents,
  not answers.
- Types are those predicted by the Decider. The gate uses dev.

| type | dev LJ vs Sol | held-out LJ vs Sol | held-out LJ vs gold | held-out Sol vs gold | cheap tier only (held-out, LJ vs Sol) |
|---|---|---|---|---|---|
| faq (Banking77) | 81.8% (n 154) | 82.1% (610) | n/a | n/a | 73.8% |
| extraction (CUAD) | 61.9% (160) | 67.9% (598) | 69.1% | 85.5% | 60.9% |
| reasoning (GSM8K) | **86.7%** (166) | **88.4%** (628) | 86.1% | 93.5% | 85.4% |
| out_of_scope (CLINC) | 60.0% (240) | 68.5% (864) | n/a | n/a | 62.5% |

- Gate at 85% (decision 18): **only reasoning passes**. faq, extraction and out_of_scope fall back to the static rule.
- The small judge is lenient. It passes 91% of out_of_scope answers where Sol passes 68%, and 79% of Nova Micro's
  CUAD answers where Sol passes 51%.
- Caveat for the slide: T only learns from cheap-tier verdicts. On dev, reasoning on the cheap tier alone is 81.9%,
  below the gate (85.4% on held-out). The gate as defined uses both tiers together.
- The CUAD gold check is strict (normalised 80-character clause prefix), so "vs gold" is a lower bound.

**Benchmark (Sol pass rate per slice).**
| slice | dev Nova Micro | dev Opus 5.5 | held-out Nova Micro | held-out Opus 5.5 |
|---|---|---|---|---|
| Banking77 FAQ | 80% | 88% | 77% | 91% |
| CUAD extraction | 52% | 82% | 51% | 83% |
| GSM8K reasoning | 30% | 99% | 20% | 98% |
| CLINC out-of-scope | 41% | 61% | 52% | 70% |

- Nova Micro's GSM8K answers average 36 tokens. With the support-assistant system prompt it often explains how to
  compute instead of giving the number.
- Opus 5.5 is weak on out-of-scope: it tends to help with the request instead of declining.

**Static threshold (dev).** Rule: the cheapest T whose dev quality reaches 90%, else the highest-quality T below 1.
- No T reaches 90%; always Opus is 83.3% on dev.
- The rule therefore picks **T = 0.95**, which in practice is "almost always Opus" (99% of traffic).

**Per-strategy results on the full held-out order (1,350 requests).**
- Learning judge in the cost. Setup = the dev benchmark ($5.61), plus the dev learning-judge pass ($0.06) for dynamic.
- Dynamic parameters were tuned on dev (judge_rate 0.10, window 10, min_samples 5, step 0.05, T0 0.55).

| strategy | quality | answers $ | judge $ | run $ | + setup $ |
|---|---|---|---|---|---|
| always Nova Micro | 53.0% | 0.02 | 0 | 0.02 | 0.02 |
| always Opus 5.5 | **86.1%** | 13.59 | 0 | 13.59 | 13.59 |
| static (T 0.95) | 85.6% | 13.16 | 0 | 13.16 | 18.78 |
| dynamic, gate on | 70.9% | 12.08 | 0.002 | 12.08 | 17.75 |
| dynamic + filter, gate on | 72.1% | 12.14 | 0.010 | 12.15 | 17.82 |
| dynamic, gate off (sensitivity) | 58.2% | 3.83 | 0.015 | 3.84 | 9.51 |

- Dev, same order of magnitude: static 83.3% for $3.54; dynamic (gate on) 68.9% for $3.25; always Nova Micro 54.2%.
- **No configuration reaches the 90% floor on dev or held-out**, not even always Opus. Every tune configuration (192)
  also misses it.
- On the FAQ→GSM8K→FAQ shift order, always Opus and static reach 93.0% because that mix favours Opus. Dynamic reaches
  74.8% (filter 76.7%).

**Why dynamic loses quality: the cap again (section 2).**
- Sol fails Nova Micro on 80% of GSM8K items, yet reasoning's T can only rise to 0.70.
- 96 of 300 held-out GSM8K items have Decider confidence ≥ 0.80. They stay on Nova Micro whatever T does.
- Sensitivity with t_max 0.95 (open question, not a decision): dynamic + filter reaches 79.5% on held-out (T_reasoning
  → 0.90), and 83.2% on the shift order. It is still below always Opus.

**Judge cost no longer dominates (section 1).**
- With the small judge, run-time judging costs $0.002–0.06 per strategy on held-out, against answer costs of $3–13.
- The open question is now quality, not judge cost.

**Stress test (decision 19).**
- Held-out order: Banking77 half, then **78 GSM8K items the Decider classified as reasoning with confidence ≥ 0.80 and
  that Sol fails on Nova Micro**, then Banking77 half. The labels and Sol choose these items on the harness side only;
  the router never sees why they are in the burst.
- Filter **off** (uniform 10%): 9 burst items judged. T_reasoning rises 0.55 → 0.60 after 68 burst requests.
- Filter **on** (uncertainty < 0.80 + 5% random, inverse-probability weights): 5 burst items judged. **T does not move.**
- In both cases 96% of the burst still goes to Nova Micro, and burst quality is 3.8%. Those items sit above any T
  allowed by the 0.70 cap.
- Dev has the same outcome, with 13 burst items: neither variant moves.
- By decision 19's own rule, **the filter should be removed**. The result holds with the gate on, the gate off and
  t_max 0.95.

**What this means for the story (section 7).**
- With this data, the honest message is option 3, robustness over saving, or a narrower claim: dynamic routing only
  for reasoning, where the small judge agrees ≥ 85%.
- "Cheaper at the same quality" is not supported. Never call the floor "guaranteed" (decision 21).

### 9. Event-driven router and offline what-ifs (dev only, $0, 2026-10-31 22:15–23:00)

No model was called: total spend is still $27.23. Everything below is a replay of the recorded DEV run (360 items).
The dev run has every answer the replay needs: both Nova Micro and Opus 5.5 for all 360 items (720 answers), each
with a GPT-5.6 Sol verdict and a Ministral verdict. Nothing is missing, so no fill-in pass is needed. Held-out was not
opened. **Caveat:** configurations are chosen and scored on the same dev items. These numbers are optimistic and are not
slide material until held-out has been run once, with everything frozen.

**Design.** The router is now a projection of an append-only event log (`demo/events.py`, `demo/event_router.py`).
The log is plain JSONL and doubles as the audit trail. A real bus can replace the in-process one later.
- **Request events:** `RequestRouted`, then `AnswerProduced`, then `JudgmentRecorded` (judge, verdict, cost, used_for).
  A cascade adds `Escalated` and a second `AnswerProduced`.
- **Policy events:** a per-type threshold consumer reads learning verdicts and emits `PolicyUpdated`, with the reason
  (window quality vs floor).
- **Gate events:** `AgreementMeasured` (small judge vs Sol on dev) drives the gate consumer. It emits `GateChanged`;
  below 85%, a type falls back to the static rule.
- **Sol verdicts** are logged with `used_for=score`. No router consumer reads them, and the schema rejects them as a
  learning signal.
- **Policy per type.** Each type gets its own policy: always Nova, always Opus, static (optionally with its own T),
  dynamic, or cascade.
- **Sample logs:** `demo/data/events/dev.stream.*.jsonl`.

**Sanity check.** The event pipeline reproduces §8's dev numbers exactly for all five strategies: always Nova 54.2%,
always Opus 83.3%, static 83.3% at $3.544, dynamic 68.9% at $3.253, dynamic + filter 70.3% at $3.279. Same quality,
same candidate and judge cost, same judged count, same final thresholds. This is also a unit test.

**What-ifs** (`demo/whatif.py`, table in `demo/data/whatif.dev.md`):
- **(a) Small judge for reasoning only, others static:** this is the gated setup, 68.9%. Letting all four types learn
  is worse: 58.1% at $0.986.
- **(b) Uncertainty filter:** off 68.9%, on 70.3%. A small difference, and the stress test (§8) still says drop it.
- **(c) Threshold cap and step.** Caps 0.70 / 0.80 / 0.90 / 0.95 give identical results at step 0.05; step 0.10 gives
  69.4%.
  - On dev the cap is not the binding limit. The controller gets about 10 verdicts, so the threshold moves once.
  - Only a faster loop moves it: step 0.10, cooldown 1, min 5, judge rate 30%, cap 0.95. That reaches 78.3% at $3.455
    (reasoning 77.1%).
- **(d) Per-type floor = 1.00 or 0.95 × Opus's small-judge pass rate:** no change on dev, for the same reason.
- **Cascade on reasoning:** Nova answers first; if the small judge says the answer is wrong, the request escalates to
  Opus, and both costs count.
  - Overall 82.2% at $3.491, vs static 83.3% at $3.544.
  - Reasoning alone: 94.0% at $0.295, vs Opus 98.8% at $0.348; 65 of 83 requests escalated.
  - A cascade on all four types ignores the gate: 71.4% at $0.864.

**Policy per type (composite).** For each Decider type, pick the cheapest policy whose dev quality is at least Opus's
quality on that type.
- **Picks:** faq static T 0.65; extraction always Opus; reasoning static T 0.85; out_of_scope static T 0.95.
- **Result:** **83.6% at $3.165**, vs static 83.3% at $3.544 and always Opus 83.3% at $3.582. That is about 11% cheaper
  with no loss on any type (in-sample).
- At 0.98 × Opus: 83.1% at $2.935. At 0.95 × Opus: 81.4% at $2.553, with the cascade chosen for reasoning.
- No dynamic policy is selected for any type.

**Why the dynamic threshold cannot help here: the confidence is the wrong signal.**
- **Type accuracy:** the Decider's confidence predicts the type well. Accuracy is 62% below 0.5 and 97–100% at 0.8 or
  above (ECE 0.165, under-confident at low confidence).
- **Nova success:** the confidence does not predict whether Nova Micro will succeed. AUC per true type is 0.48–0.59, and
  Nova's pass rate is 40–52% at confidence 0.7 or above.
- **GSM8K:** 23 items have confidence 0.8 or above; Nova fails 13 of them.
- **Consequence:** a threshold on this confidence trades type certainty, not answer quality. That is why per-type static
  rules and the cascade, which checks the answer itself, do better than learning T.

**Misclassification.** 46 of 360 dev items are misclassified, mostly Banking77 FAQ predicted as out_of_scope (42).
- **Routed by the Decider's type:** the composite reaches 83.6% at $3.165.
- **Routed by the true type (oracle):** 82.8% at $3.027.
- **So:** on dev, misclassification costs about $0.14 (+4.6%), not quality. The misrouted FAQs go to Opus and pass 89%.

**Prepared, not run** (`demo/prompt_fix.py`, config `prompt_variants.v2`):
- **Prompt fixes:** a GSM8K prompt that ends with "Final answer: <number>", and an explicit out-of-scope refusal.
  The prompt is chosen by the Decider's predicted type, so the paid pass also measures what misclassified requests get.
- **Pass scope:** 203 dev items, 406 answers; each gets a Sol verdict and a small-judge verdict.
- **Cross-family check** on a 100-answer sample, using DeepSeek V3.2 on Bedrock. Its price is from the AWS Price List
  API: $0.62 / $1.85 per 1M tokens.
- **Estimate:** typical $6.11 (the conservative formula; recorded costs of the same answers suggest about $2.56), worst
  case $19.86. Both fit the $65 budget.

**Cross-family check (Tech-e-lla).** The final judge (GPT-5.6 Sol, OpenAI) must get a cross-family second opinion on a
sample of any candidate from its own family, such as GPT-5.6 Luna if it becomes a candidate. The same applies to an
Anthropic judge with Opus or Haiku. Today Nova (Amazon) and Opus (Anthropic) share no family with Sol, so the mandatory
sample is empty. The ready command still takes a 100-answer calibration sample.

**Dev only.** Every model × reasoning-level × prompt choice is selected on dev only. Held-out is used exactly once, with
everything frozen.

**What needs new paid calls:**
- The effect of both prompt fixes on Nova and Opus quality, and therefore on the composite and the cascade.
- Small-judge agreement on the new answers, since the 85% gate could change.
- DeepSeek-vs-Sol agreement.
- Whether any dev pick holds on held-out.
