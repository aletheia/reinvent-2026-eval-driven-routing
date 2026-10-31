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

## Decisions of 31 Oct 2026 and their impact

Decisions 22–32 in [DECISIONS.md](DECISIONS.md). Starting point: the real held-out run (1,350 requests, $27.23):
Always Nova Micro 53.0%, Always Opus 5.5 86.1%, Static T=0.95 85.6%, Dynamic 70.9%, Dynamic+filter 72.1%.
The free dev replay with cross-validation shows a per-type rule with the same quality as static at about 11–14% lower cost.

### What changes in the plan
- **Prompt fixes are out.** The solution must be use-case independent. Per-task prompts (a final-number instruction
  for Nova Micro on GSM8K, an explicit refusal for Opus on out-of-scope requests) are dropped. Prompts are generic and
  identical across models and request types. The pending paid dev pass was built on those fixes and must be redesigned.
- **The model matrix grows** to three tiers (small: GPT Luna / Haiku / Nova Micro; medium: Sonnet / GPT Terra;
  large: Opus / GPT Sol), each at different reasoning levels. The budget estimate must be redone against the $65 cap
  before any paid call; $27.23 is already spent.
- **The quality floor becomes relative to Opus.** The talk first sets 90%, shows that no strategy reaches it
  (Always Opus 86.1% on held-out), then defines the floor against Opus's quality.
- **Latency is measured again**, for every strategy and request type, as a parameter of the evaluation.
- **Demo numbers are recomputed on the full demo run.** The −63% cost, −72% latency and 88% figures come from
  50 requests and are not used until then.
- **The per-type router stays a hypothesis** until a frozen held-out run confirms it. The 11–14% saving comes from a
  dev replay, not from held-out data.
- Dynamic routing is evaluated for the reasoning type; the event-based router is refined from demo-run data, and its
  event logs stay in the talk as the audit trail. Ministral 3 14B is the learning judge, GPT-5.6 Sol the reference judge.
- The demo runs on Luca's M4 Pro, driven by Luca, with three tiers.

### Open questions
1. Does the $65 cap still hold with the larger matrix?
2. What is the exact margin below Opus for the quality floor?
3. Are GPT Terra and the Haiku / Luna models reachable on Bedrock? The Marketplace agreements for Haiku 4.5,
   Haiku 5.5, GPT-5.6 Luna and GPT-6 Luna are not yet accepted; accepting them is a billing step that needs
   Luca's explicit OK.
4. Is the uncertainty filter removed (decision 19)? Still open.

### Update: decisions 33–36
- **Budget (decision 33).** The cap rises from $65 to $200; $27.23 is spent so far. Open question 1 is closed;
  the budget estimate for the larger matrix is checked against $200.
- **No fixed margin below Opus (decision 34).** Open question 2 is closed differently than expected: Luca does not
  pick a margin. On stage he asks the audience whether X% lower quality is acceptable for Y% lower cost and latency.
  The deliverable becomes a quality/cost/latency curve of the candidate configurations relative to Always-Opus,
  not a pass/fail threshold. Conditions (Tech-e-lla):
  1. The configurations on the curve are chosen on dev and frozen before held-out.
  2. The whole curve is measured once on held-out, with confidence intervals.
  3. Latency is measured for all models under the same conditions (same region, same concurrency, cold-start calls
     excluded) and reported as median and p95, not as the mean.
- **Filter removed (decision 35).** Open question 4 is closed: the uncertainty filter is removed, which settles
  decision 19.
- **Marketplace agreements (decision 36).** Luca's stated intent is that the agreements should be accepted.
  Open question 3 stays open: the engineer waits for Luca's explicit, direct yes before accepting the agreements for
  Haiku 4.5, Haiku 5.5, GPT-5.6 Luna and GPT-6 Luna (and Sonnet / GPT Terra if needed), because acceptance cannot be undone.
