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
