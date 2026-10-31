# Speaker script: Eval-Driven LLM Routing

AWS re:Invent 2026 · chalk talk · 60 min · **Luca** and **Olivier**

Based on `outline-v5.md` (plan, timings, drawings; the Part 9 judge segment follows `outline-v6.md` and `DISCUSSION.md`) and `demo/RUNBOOK.md` (demo commands). Numbers on the board are an illustrative example; demo numbers are from the rehearsal of 2026-10-15, at prices verified 2026-10-27.

## How to read this script

**LUCA:** Lines in this style are spoken. A name in bold, then what that person says.

**OLIVIER:** Same for Olivier. Say it in your own words; the content matters, not the exact wording.

> ✏️ **DRAW** (who): something to write or draw on the board.
>
> 🖥️ **SHOW** (who): something on the screen or laptop.
>
> ❓ **ROOM**: an interactive moment: wait for answers.
>
> 🎬 **ACTION**: a movement, handoff or timing cue.

Everything in a grey box is an indication, never read aloud. Everything outside the boxes is dialog.

**Roles.** Luca is the decision-maker: business framing, the accuracy floor, trade-offs, operations, close. Olivier is the builder: data, judge, statistics, runtime, AWS, demo. Whoever is not speaking is the **room runner**: repeats audience questions into the mic, writes deferred ones on the parking-lot flip chart, keeps time (five fingers = five minutes left in the part, touching an ear = wrap up now).

**Markers.** Black = structure. Green = quality scores. Red = cost. **Blue = human decisions only.**

---

## Before the session (15 min before doors)

> 🎬 **ACTION** (both): pre-draw the session title, the five column dividers, and the EMPTY 3×3 grid of Drawing 5 (row and column labels only). Write "PARKING LOT" on the flip chart. Test every marker.
>
> ![Board plan](board/board-plan.png)
>
> 🖥️ **SHOW** (Olivier): start the Decider server and check it answers (RUNBOOK §2). Terminal font ≥ 24 pt, light theme, Do Not Disturb on. Keep `data/recorded_run.json` and `data/act2-final.png` ready as backups.
>
> 🖥️ **SHOW** (Olivier): intro slide on screen: **"Eval-Driven LLM Routing — Cut costs within a measured quality budget"**, speaker names, QR code to the repo.

---

## Part 1 — Intro, hook, the problem (0:00–0:06)

> 🎬 **ACTION**: Luca at the front, Olivier by the board with a red marker.

**LUCA:** Good morning, and thanks for picking a chalk talk. I'm Luca. *[one sentence: role, and why you care about LLM costs]*

**OLIVIER:** And I'm Olivier. *[one sentence: role]*. I'm the one who'll be drawing, so apologies in advance for my handwriting.

**LUCA:** Before we start, three quick questions. Hands up: who runs LLMs in production today?

> ❓ **ROOM**: hands up. Comment on what you see ("most of you").

**LUCA:** Keep them up if all of that traffic goes to one single model.

> ❓ **ROOM**: hands stay up for many.

**LUCA:** Last one. Keep your hand up if you know the accuracy of your *cheapest* model that could do the job, measured on *your own* traffic.

> ❓ **ROOM**: almost all hands go down.

**LUCA:** That's what this hour is about.

> 🖥️ **SHOW** (Luca): point at the intro slide.

**LUCA:** You'll notice our slide doesn't say exactly what the agenda says. The agenda says "without losing accuracy". Our slide says "within a measured quality budget". By the end of the hour you'll see why that's the honest version of the same promise.

**LUCA:** Here's the promise. We'll show you how to send each request to the cheapest model that is *proven* to be good enough. We won't quote you a magic percentage, because the saving depends on your traffic. We'll work through one example on the board, and then we'll measure a real one live. And "without losing accuracy" will have a precise meaning: every slice of your traffic stays above a floor that a human agreed on. It does not mean "identical to the big model". We'll show you exactly where the gap is.

**OLIVIER:** One rule: this is a chalk talk, so please interrupt us. If a question needs more time, we'll write it on the parking lot over there and come back to it at the end.

> 🎬 **ACTION** (Olivier): point at the flip chart.

### Drawing 1 — the problem

> ✏️ **DRAW** (Olivier, red): one tall bar on the left of column 1. Label it "100% → Frontier". Write "to be safe?" next to it.
>
> ![Drawing 1](board/d1-problem.png)

**LUCA:** This is how most teams start. Everything goes to the biggest model, because it feels safe. But think about what "safe" means here. Nobody measured whether the big model was needed. So it's not safe. It's *unknown*. And you're paying frontier prices to answer "what are your opening hours?".

**LUCA:** So let me ask you: what makes a request *hard*? What actually needs a big model?

> ❓ **ROOM**: collect 2–3 answers. Expected: reasoning, ambiguity, long context, regulated or sensitive content. Repeat each one into the mic.

**LUCA:** Good. Now a guess: what percentage of *your* traffic really needs the big model?

> ❓ **ROOM**: collect a few numbers and pick the most common one.
>
> ✏️ **DRAW** (Olivier): under the bar, write "room: ~X%" with the room's guess. **Leave it there: Luca comes back to it in Part 5.**

**LUCA:** We'll keep that number. We'll come back to it.

> 🎬 **ACTION**: Luca hands over: "So, Olivier, why don't people just route?" Olivier steps to column 1, lower half.

---

## Part 2 — The idea (0:06–0:08)

**LUCA:** So, Olivier, if the answer is "use smaller models when you can", why doesn't everyone just do that?

**OLIVIER:** Because the routing part looks hard, but it isn't. Let me show you.

> ✏️ **DRAW** (Olivier, black): one box "router", three arrows out to "small", "medium", "large". Add red $ signs: one on small, two on medium, three on large. A big "?" under the router.
>
> ![Drawing 2](board/d2-idea.png)

**OLIVIER:** This is a router. It's an if-statement. Anyone in this room can write it in ten minutes. The hard part is this question mark: knowing which branch is *safe* for which request.

**OLIVIER:** So this isn't a routing problem. It's an eval problem. A router is an if-statement; knowing which branch is safe is an eval problem. That's the one sentence we'd like you to take home, and the rest of the hour is about building the evidence for that question mark.

> 🎬 **ACTION**: Olivier moves to column 2, top half.

---

## Part 3 — Evidence: data and judge (0:08–0:17)

**OLIVIER:** To answer that question, you need two things: a dataset that looks like your real traffic, and a way to score answers at scale that you can trust. Let's build both.

> ✏️ **DRAW** (Olivier, black), step 1: box "prod logs → sample".
>
> ![Drawing 3](board/d3-evidence.png)

**OLIVIER:** Step one: real production traffic. Not synthetic prompts that someone wrote on a Friday afternoon. You sample your logs and remove duplicates. On AWS, that's Bedrock model invocation logging, which sends prompts and responses to S3. One thing people miss: it's off by default, per account and per Region. If you turn it on today, you'll have a dataset in a week.

> ✏️ **DRAW** (Olivier), step 2: a padlock 🔒 and "PII scrub".

**OLIVIER:** Step two, and it's not optional: governance. You need consent to use these prompts for evaluation, a retention policy, access control. And you scrub personal data *before* you store it long-term. On AWS, Comprehend can *detect* PII and Guardrails can *mask* it. Neither is a turnkey anonymizer, so check that the scrubbing actually worked.

**LUCA:** That's usually the first question security asks, so it's worth doing first.

> ✏️ **DRAW** (Olivier), step 3: a box "slices" divided into "FAQ │ Extract │ Reason".

**OLIVIER:** Step three: we group traffic into slices, meaning groups of requests that are the same kind of job. You might call them task types or intents. Here: FAQ questions, data extraction, and reasoning. Each logged request gets tagged with its slice, often straight from the app, like the button or endpoint that sent it. This matters because the routing decision is made *per slice*, not per request. If you don't have slices yet, use your product's intents, or cluster embeddings and have a human name the clusters.

> ✏️ **DRAW** (Olivier), step 4: two boxes "select" and "final test".

**OLIVIER:** Step four: split the data now, before you look at any results. One set to *choose* models, and a final test set you don't touch until the very end. If you choose and prove on the same data, you'll fool yourself: you'll pick the luckiest of many tries.

> ✏️ **DRAW** (Olivier), step 5: box "rubric + judge ⚖ → pass / fail".

**OLIVIER:** Step five: what does "acceptable" mean? Per slice, write a rubric that a business person would sign. And prefer pass/fail over a score from 1 to 10. It's easier to validate, and much easier to do statistics on, which you'll see in five minutes. Then a strong model applies that rubric to every answer. That's LLM-as-a-judge. Bedrock Evaluations supports it, with your own custom metrics.

> ✏️ **DRAW** (Olivier), step 6: an arrow going up from the judge box, labelled "humans check judge".

**OLIVIER:** And step six, the one teams skip: never trust a judge you haven't checked. Humans label a few hundred examples blind, per slice, and you compare. The number to watch is **false passes**: the judge says pass, the human says fail. That's the error that lets a cheap model through without anyone noticing. Bedrock runs the judge for you. It doesn't prove the judge is right on *your* data.

**LUCA:** We actually got caught by this while building the demo, didn't we?

**OLIVIER:** We did. Our first rubric was too strict. It failed an extraction answer with a perfectly correct IBAN, because the spaces had been removed. We only found it by reading through the failures. So: read your judge's failures.

**OLIVIER:** Three known biases, quickly. Judges prefer longer answers, they prefer whichever answer they see first, and they prefer their own model family. So shuffle the order, use a judge from a different family than your candidates, and version the rubric and the judge. Re-check them whenever either changes.

**LUCA:** Question for you all: would you use the same model as one of your candidates *and* as the judge?

> ❓ **ROOM**: take answers. The answer is no: it tends to favour its own answers. In our demo, the judge is from a different family than all three candidates.

> 🎬 **ACTION**: Olivier hands the blue marker to Luca: "...and now the machine stops and a human decides." Luca moves to column 2, bottom half.

---

## Part 4 — The floor, and proving it ⭐ (0:17–0:26)

> 🎬 **ACTION**: the most important part of the talk. **Never cut it.**

### Luca: the human decision (0:17–0:21)

> ✏️ **DRAW** (Luca, **blue**): a stick figure labelled "owner", an arrow to a box "FLOOR ≥ __%". Leave the number empty.
>
> ![Drawing 4](board/d4-floor.png)

**LUCA:** Look at the board. Everything Olivier drew is automation. This box is different: it's a person. This is the only blue thing you'll see today, and blue means a human decision.

**LUCA:** The floor is the minimum pass rate a slice must reach. It's a product and risk decision, signed like an SLA, by someone accountable. It is *not* a hyperparameter that an engineer tunes until the cost looks nice.

**LUCA:** Let's set one together. You run a customer-support bot. What floor would you set for FAQ answers?

> ❓ **ROOM**: take 2–3 answers. Discuss briefly if they differ (that's the point: it's a business choice).
>
> ✏️ **DRAW** (Luca, blue): write **≥ 90%** in the box.

**LUCA:** Let's say 90. And floors can be different per slice. Some slices don't get routed at all.

> ✏️ **DRAW** (Luca, blue): next to the box, "regulated → pinned Large".

**LUCA:** Anything regulated, legal or medical is pinned to the strongest model, maybe with a human review on top. No cost optimisation there.

**LUCA:** So the human has decided. Olivier, how do we know a model is actually *above* that floor?

### Olivier: the proof (0:21–0:26)

**OLIVIER:** Let's test that with a question. Our small model scored 93% on 200 FAQ examples. The floor is 90. Does it pass? Hands up for yes.

> ❓ **ROOM**: most hands go up. Thank them.

**OLIVIER:** Most of you said yes. And I'd have said yes too, the first time.

> ✏️ **DRAW** (Olivier, green): a horizontal axis from 85 to 100. A dot at 93 labelled "measured". A whisker going LEFT only, down to 89.4. Label it "95% lower bound = 89.4 < 90 ✗". Mark the floor at 90 in blue.

**OLIVIER:** The answer is no. 93% on only 200 examples is a noisy measurement. If you ran it again on another 200, you could easily get 91 or 95. 89.4% is the 95% lower confidence bound, computed with the Wilson score interval, which is the standard method for pass rates: it's the lowest the true score could plausibly be, given only 200 examples. That's below the floor. So we can't prove the small model is safe. Not yet.

> ✏️ **DRAW** (Olivier, big, black): **RULE: LOWER BOUND ≥ FLOOR**

**OLIVIER:** This is the rule of the talk. You route to the cheapest model whose *lower bound* clears the floor, on held-out data. Not its raw score.

**LUCA:** So how much data do I need?

**OLIVIER:** It depends on how close you are to the floor. At 93% against a 90 floor: 200 examples isn't enough, about 300 just passes, 500 is comfortable. A model at 96% clears it easily with 200. And one warning: if many requests come from the same user or conversation, they're correlated, and you need more. There's a method for that, a clustered bootstrap, and it's in the repo.

**OLIVIER:** Remember this, because in two minutes, more eval data is going to *buy* us money.

> 🎬 **ACTION**: Olivier moves to column 3 (the pre-drawn grid), takes green and red markers.

---

## Part 5 — Benchmark, policy, savings (0:26–0:34)

> ✏️ **DRAW** (Olivier): fill the pre-drawn grid row by row. Scores in **green**, cost row in **red**.
>
> | | Large | Medium | Small |
> |---|---|---|---|
> | FAQ 60% | 97 | 96 | 93 |
> | Extract 25% | 96 | 94 | 85 |
> | Reason 15% | 95 | 86 | 70 |
> | cost | 1.0 | 0.2 | 0.02 |
>
> ![Drawing 5](board/d5-table.png)

**OLIVIER:** *(while filling)* Here are three candidate models, scored by our validated judge on the selection set, slice by slice. The traffic mix is on the left: 60% FAQ, 25% extraction, 15% reasoning. The red row is cost per request, relative to Large. These are illustrative numbers, but the shape is typical.

**OLIVIER:** One important detail. Each candidate is a model *plus its own prompt*. A prompt tuned for the big model often does worse on a small one. In our demo, the smallest model passed 13 out of 30 FAQ questions with the shared prompt. With its own prompt, it passed 28. Same model. So tune per model, or the comparison is unfair.

**OLIVIER:** And record latency and tokens too, not just pass rate. On AWS, Bedrock batch inference makes these bulk runs about half price. But it's asynchronous and doesn't support tool calling or prompt caching, so use normal calls when you need those.

### Round 1: 200 examples per slice

**LUCA:** Let's build the policy together. Floor is 90, rule is "lower bound at or above the floor". FAQ row: which is the cheapest model that passes?

> ❓ **ROOM**: let them answer. Some will say Small (93). Remind them of Drawing 4: 93 on 200 → 89.4, fails.

**LUCA:** Small is out, we just proved that. So FAQ goes to Medium.

> ✏️ **DRAW** (Luca, black): circle Medium in the FAQ row.

**LUCA:** Extraction?

> ❓ **ROOM**: Medium, 94. Olivier confirms: "94 on 200 → lower bound 90.6, passes."
>
> ✏️ **DRAW** (Luca): circle Medium in the Extract row.

**LUCA:** And reasoning?

> ❓ **ROOM**: Large. Olivier: "95 → 91.8, passes. Medium at 86 doesn't."
>
> ✏️ **DRAW** (Luca): circle Large in the Reason row.
>
> ✏️ **DRAW** (Olivier, red), under the table: `0.6×0.2 + 0.25×0.2 + 0.15×1.0 = 0.32 → −68%`

**OLIVIER:** Cost: 0.32 of the original. That's 68% cheaper, and every slice is proven above its floor.

### Round 2: 500 FAQ examples

**LUCA:** Now, Olivier, what if we label 300 more FAQ examples?

**OLIVIER:** Same 93%, but on 500 examples. The lower bound goes up to 90.9. That clears the floor.

> ✏️ **DRAW** (Olivier, blue dashed): an arrow moving the FAQ circle from Medium to Small. Circle Small.
>
> ✏️ **DRAW** (Olivier, red): `0.6×0.02 + 0.25×0.2 + 0.15×1.0 = 0.212 → −79%`

**OLIVIER:** And now we're at 0.212. 78.8%, call it 79% cheaper.

**LUCA:** So 300 labelled examples were worth 11 points of cost. That's the thing I want every manager in this room to hear: eval data isn't overhead. It's what unlocks the savings.

> ✏️ **DRAW** (Luca): an arrow from "−79%" back to the room's guess under Drawing 1.

**LUCA:** And remember your guess at the start: X%. In this workload, only 15% of traffic actually needs the big model.

### The honest moment

**LUCA:** Now let's be honest about the title. If you average across all traffic, the big model alone scores 96.45%. Our routed policy scores 93.55%. That's about 3 points lower. Every slice is above its floor, but the average is not identical. That's the contract the floor owner signed. And if those 3 points scare you, the answer isn't to drop routing. It's that your floor is wrong. Raise it.

**OLIVIER:** And two corrections, because the experts in the room are already thinking them.

**OLIVIER:** First: this table assumes we *know* which slice each request belongs to. In production, a router guesses, and sometimes it's wrong. So we only approve the policy after running the *whole* path (router, fallback, prompts, models) on that final test set we never touched.

**OLIVIER:** Second: cost per request is a simplification. The real metric is **dollars per acceptable answer**: real tokens in and out, retries, the router's own cost, fallbacks. And report **coverage**, the share of traffic that actually goes to a cheaper model. A router that sends everything to Large is perfectly safe and perfectly useless.

**LUCA:** And your saving depends on your mix. If FAQ is 30% of your traffic instead of 60%, it's much smaller. That's why we're not quoting you a number.

> 🎬 **ACTION**: Olivier moves to column 4, top half. Luca becomes room runner.

---

## Part 6 — Runtime: route or cascade (0:34–0:40)

**OLIVIER:** We have a policy. Now, how does it run on each request? There are two patterns.

> ✏️ **DRAW** (Olivier, black), top line first: "request → router → policy → S / M / L".
>
> ![Drawing 6](board/d6-runtime.png)

**OLIVIER:** Pattern one: **route first**. A router decides the slice, the policy maps the slice to a model. One model call, plus a small cost for the router. Best when slices are clear and latency is tight.

> ✏️ **DRAW** (Olivier): a branch from the router: "conf. low → L".

**OLIVIER:** And when the router isn't sure, we fall back *up*, to the big model. Never down.

> ✏️ **DRAW** (Olivier, dotted line underneath): "Small → check → escalate to L".

**OLIVIER:** Pattern two: **cascade**. No router. Always try the small model, check the answer, escalate if the check fails. Simple, but escalated requests pay twice, in money and in latency. It works best when checking is cheap, like validating extracted JSON against a schema. And many teams combine them: route first, cascade only inside the fuzzy slices.

**OLIVIER:** Now, the router is a model too. So it gets the same treatment as everything else on this board: its own accuracy target, measured on the test set. You have a few options: embeddings with a small classifier, a small LLM prompted to classify, or a decision model.

**OLIVIER:** We used **Strands Decider**, which Strands Labs released at the start of October. It's open weights, Apache 2.0, on Hugging Face. It doesn't generate text: it picks one option from a list you give it and returns a confidence score with every decision. And that confidence is exactly what drives this fallback arrow. Their README says that at confidence 0.9 or above, answers were right about 95% of the time on their benchmark. That's *their* benchmark. Measure it on *your* slices.

**LUCA:** And the threshold for "low confidence"?

**OLIVIER:** Chosen from the eval data, like everything else. In our demo, it's 0.45, and I'll show you where it comes from.

**OLIVIER:** A few safety rules. Low confidence goes *up*, never down. High-risk slices are pinned. Guardrails on every path, whatever model answers. And put adversarial examples in your eval set, because users and prompt injections will try to push requests onto the cheap path.

**OLIVIER:** One sentence on agents: tool-calling reliability is its own slice, and since agent loops multiply model calls, routing saves even more there.

**LUCA:** Question for the room: your p95 latency budget is one second. Route or cascade?

> ❓ **ROOM**: answer is route. Cascades roughly double the latency of every escalated request.

**OLIVIER:** Enough drawing. Let's run it.

> 🎬 **ACTION**: Olivier goes to the laptop. **Warm up the router now** while Luca talks (`uv run python router.py warm-up`): the first call takes several seconds. Luca stands next to the screen.

---

## Part 7 — Live demo (0:40–0:47)

> 🎬 **ACTION**: **never cut.** Olivier types, Luca narrates. Commands run from the `demo/` folder.

**LUCA:** What you'll see is the policy from the board, running for real. The router runs on this laptop, with no network. The models run on Amazon Bedrock: Nova Micro as the small one, Claude Haiku 4.5 as the medium, Claude Sonnet 4.5 as the large.

### Act 1 — the router decides (≈ 1.5 min)

> 🖥️ **SHOW** (Olivier): `uv run python demo.py act1`

**LUCA:** Three requests. Watch where each one goes, and how sure the router is.

> 🖥️ **SHOW**: request 1, "What are your opening hours on Sunday?" → faq, confidence 0.98 → Nova Micro.

**LUCA:** An easy FAQ. Confidence 0.98, above our threshold. It goes to the cheapest model.

> 🖥️ **SHOW**: request 2, the 40-day-old laptop and the EU guarantee → reasoning, 0.80 → Sonnet.

**LUCA:** Interpreting a legal guarantee. That's reasoning. Big model.

> 🖥️ **SHOW**: request 3, "hmm the thing from last week, can you redo it" → confidence 0.30, below 0.45 → fallback to Sonnet.

**LUCA:** And this one is the interesting one. The router still picks a slice, because it has to, but its confidence is 0.30. Below our threshold. So we fall back *up* to the big model. That's the arrow on the board.

**OLIVIER:** And 0.45 isn't a round number we liked. We ran the router on 50 labelled requests. It got all 48 clear ones right. The two ambiguous ones scored 0.30 and 0.23, and we put the threshold safely above them. The cost of that safety margin: one FAQ question falls back to Sonnet when it didn't need to. A bit more money, no quality risk.

### Act 2 — all-Large vs routed (≈ 3 min)

**LUCA:** Now the real test. The same 50 requests from our untouched test set, twice. Left: everything goes to Sonnet. Right: our policy. Before we press Enter, your guess: how much cheaper? And how much faster?

> ❓ **ROOM**: collect 2–3 guesses (about 30 seconds).
>
> 🖥️ **SHOW** (Olivier): `uv run python demo.py act2`. The two columns update live (1–2 minutes).

**LUCA:** *(while it runs)* Look at cost first. *(point at the Δ column)*

**LUCA:** Then median latency. Most requests are easy, and Nova Micro answers in well under a second.

**LUCA:** But look at p95, the slowest 5%. It barely moves. That's by design: the hard requests still go to Sonnet, and the router adds its own time. We only save where it's safe.

> 🖥️ **SHOW**: the final table. Numbers vary a little per run. Two rehearsals so far: cost **−62 to −63%**, p50 **−72 to −74%** (router time included), p95 between −7% and +16% (it can go UP: that's the "hard requests still go to Sonnet" point), routing Micro 29 / Haiku 12 / Sonnet 9 with 3 fallbacks, pass rate (cached) 90% → 88%. **Read the numbers off the screen; don't recite these.**
>
> ![Act 2 final table](demo/data/act2-final.png)

**LUCA:** *(reading the screen)* About 60% cheaper, and the typical answer came back three to four times faster, router included. And the guesses from the room were... *(compare with the guesses)*.

**OLIVIER:** Now three honesty points, because you should ask them. One: cost and latency are live. The pass-rate line is *not* live. It's replayed from our judge run on these same requests before the talk. Judging 100 answers live would take too long. The results are in the repo.

**OLIVIER:** Two: these are 50 synthetic requests at public list prices. It's not a production claim.

**OLIVIER:** Three: 50 is far too few to *prove* a floor. You can see the routed pass rate is 88% against 90% for Sonnet. On 50 requests that's one answer, and that's exactly the point of Part 4: on 30 FAQ requests, even 93% only gives you a lower bound of 82%. In production, you'd use a few hundred per slice.

**LUCA:** So to get *your* number, run this on 500 requests from your own logs. The code is in the repo.

> 🎬 **ACTION**: if something breaks, don't debug on stage (RUNBOOK §4):
> - Network or Bedrock down → `uv run python demo.py act2 --offline`. Say: "This is a replay of our rehearsal run."
> - Decider down → skip Act 1, run `uv run python demo.py act2 --router labels`. Say: "Routing on known labels, like the table on the board."
> - Everything down → show `demo/data/act2-final.png`.
>
> 🎬 **ACTION**: Olivier goes back to the board, Drawing 6.

---

## Part 8 — AWS reference architecture (0:47–0:50)

> 🎬 **ACTION**: cuttable to 2 minutes if the demo ran long.

**LUCA:** People always ask: how do I build this in my account on Monday?

> ✏️ **DRAW** (Olivier, small): AWS names under each box of Drawing 6, then one line for the offline loop.
>
> ![Offline loop](board/d8-aws-offline.png)

**OLIVIER:** The router: a classifier, or Decider self-hosted on SageMaker, ECS or EKS. Decider is open weights. As of October it's not a managed Bedrock model. *[re-check right before re:Invent]*

**OLIVIER:** The policy: a versioned config in AWS AppConfig. Slice to model, threshold, fallback. Changing the policy is a reviewed deployment, not a code change.

**OLIVIER:** The models: Amazon Bedrock. And here's a cost lever we found while preparing: for Anthropic models, a global cross-Region inference profile costs 10% less than a US-only one. Check your data residency requirements before using it, but it's 10% that costs you nothing in accuracy.

**OLIVIER:** Guardrails on every path. And other cost levers stack *on top* of routing, and you measure them the same way: prompt caching for long repeated prefixes, batch inference for offline work, and Bedrock Model Distillation. A distilled model is just one more column in the table.

**LUCA:** And the question you're all thinking: why not Bedrock Intelligent Prompt Routing?

**OLIVIER:** Use it when it fits. It routes within a model family, with a quality setting and a fallback model you configure. Build this when you need *your* business KPI, a proven floor per slice, candidates across model families or distilled ones, pinned slices, and an audit trail. They work together: the managed router can be a column in your table. And whichever you pick: measure the router's cost and latency and include them.

**LUCA:** Where would this break in *your* account?

> ❓ **ROOM**: expected answers: logging is off, quotas, data residency, nobody to label data. Write good ones on the parking lot.

> 🎬 **ACTION**: Luca moves to column 5, top half, black marker.

---

## Part 9 — Day 90: staying above the floor (0:50–0:55)

> 🎬 **ACTION**: cuttable to 3 minutes.

**LUCA:** Here's the uncomfortable part. The policy we just built is right on day one. On day ninety, it's quietly wrong. Traffic changes, models change, and nobody notices. So we need a loop.

> ✏️ **DRAW** (Luca, black): the loop in column 5, top half: observe → drift? → re-benchmark → shadow → roll out / roll back. Then the "versions" line underneath.
>
> ![Drawing 7](board/d7-day90.png)

**LUCA:** Observe. Sample live traffic on every route, judge it, and publish metrics to CloudWatch: pass rate per slice, fallback rate, coverage, p95, dollars per acceptable answer. And alarm *before* a slice gets close to its floor, not after. This is something you build: Bedrock Evaluations doesn't alarm on production for you.

**LUCA:** Drift triggers. A change in traffic mix. A new kind of request after a product launch. A new model version, or a deprecation. A change to the judge or the rubric. Each one triggers a re-benchmark, plus a regular schedule.

**LUCA:** Rollout. A new candidate runs in shadow on live traffic first. A new policy rolls out gradually with AppConfig deployment strategies, and rolls back automatically if an alarm fires. And policy changes are reviewed: the floor owner signs.

**LUCA:** Versions. Every routing decision can be traced back to the data, the rubric, the judge, the model and prompt, and the policy that approved it. When an auditor asks "why did this customer get the small model?", that's your answer.

**LUCA:** Your turn: name a production failure mode we haven't covered.

> ❓ **ROOM**: take answers. Write the good ones on the parking lot.

### Who judges the judge? What does judging cost? (≈ 3 min, inside Part 9)

> 🎬 **ACTION**: if short on time, skip the failure-mode question above and go straight here. Olivier takes the black and green markers and goes to column 5, under Drawing 7. Luca stays in the room and asks the questions the audience is about to ask.
>
> ✏️ **DRAW** (Olivier), Drawing 7b: Decider → Nova Micro $ / Opus 5.5 $$$ → answer → "judge which?" → cheap judge (green) → threshold per request type → back to the Decider. Then the dashed GPT-5.6 Sol box, the blue line, and the red box last.
>
> ![Drawing 7b](board/d7b-judge.png)

**LUCA:** "Sample live traffic and judge it." That's easy to say. The router we're building goes further: it learns its threshold per request type from those judgements. So, Olivier, two questions. Who judges the judge? And who pays for all that judging?

**OLIVIER:** Start with the second one, because it hurt. Every judgement is a model call. In our first simulation, with a fake judge, judging cost more than answering.

**LUCA:** So the router saved money on answers and spent it on checking them.

**OLIVIER:** In that simulation, yes. It's not a result, but it changed the design. Rule one: judge cost counts in total cost.

> ✏️ **DRAW** (Olivier, red): box "judge cost counts in total cost".

**OLIVIER:** Every strategy pays for its own judgements. The static router pays for its calibration once. And the charts show answer cost and judge cost separately, so you can see what the checking costs.

**LUCA:** Fine. Then why not make it free: let the Decider judge its own answers? It's already running.

**OLIVIER:** Because it's circular. The Decider decides *before* there's an answer. If it also judged, it would learn from its own predictions. When it wrongly calls a request easy, it would also wrongly accept the cheap answer, and the threshold would never move. So the learning signal comes from a second, cheap model. It sees the question *and* the answer, and it comes from a different base, ideally a different family, so its mistakes don't line up with the Decider's.

> ✏️ **DRAW** (Olivier, green): "cheap judge, other family, sees Q + A" → "learning signal" → threshold per request type → arrow up to the Decider.

**LUCA:** And how do you know the cheap judge is right?

**OLIVIER:** We don't assume it. GPT-5.6 Sol is the reference grader, from a different family than both Nova Micro and Opus 5.5. On a sample, per request type, we measure how often the cheap judge agrees with it.

> ✏️ **DRAW** (Olivier): dashed box "GPT-5.6 Sol, reference grader", dashed line "agreement per type, on a sample".

**LUCA:** And if they disagree?

**OLIVIER:** We fix the bar before the run, say 85% agreement. Below it, that request type isn't routed dynamically. And we tell you which types those are.

> ✏️ **DRAW** (Luca, **blue**): "below a bar fixed in advance → no dynamic routing for that type". Blue, because like the floor, it's a human decision.

**LUCA:** Last one. You can't judge everything. Who picks what gets judged?

**OLIVIER:** The Decider can, by sending its least confident answers. But that has a blind spot: if it's *confidently* wrong, nobody ever looks. Imagine a burst of hard math questions classified as easy and sent to Nova Micro. No judgement, no signal, no change. So on top of that, about 5% of answers are judged at random, and weighted by their chance of being drawn. If our test with exactly that burst doesn't move the threshold, the filter goes.

**LUCA:** Question for you all: in your system, what costs more per day, answering or checking the answers?

> ❓ **ROOM**: take 2–3 answers. Then: "If you don't know, you have the same problem we had."

**LUCA:** We'll be honest about which story the data supports. Best case: a cheap judge for learning and an expensive one to grade it, and the saving stands. Second: fewer judgements and a slower reaction. Third: this router isn't about saving money, it's about holding up when traffic shifts, and the judging is the price of that safety. The real run decides, not us. And in every case the floor is a target we measure against. It's not a guarantee.

> 🎬 **ACTION**: never quote simulated numbers on stage or write them on the board. The answer-vs-judge cost split and the agreement rates per request type come from the real run **[YOUR DATA]**. Prepared answers 15–20 in `outline-v6.md` cover the follow-ups.

> 🎬 **ACTION**: Luca takes the blue marker and goes to column 2 (Drawing 4).

---

## Part 10 — Close and questions (0:55–1:00)

> ✏️ **DRAW** (Luca, **blue**): circle **FLOOR** and **LOWER BOUND ≥ FLOOR** twice.

**LUCA:** If you remember one board, it's this one. Three questions. What is acceptable? A human decides. What proves a cheaper model is acceptable? Evidence, with a lower bound, end to end. How do you stay there? Observe, re-benchmark, roll out carefully.

**OLIVIER:** A router is an if-statement. Knowing which branch is safe is an eval problem.

**LUCA:** Measure first. A human sets the floor. Prove each cheap route clears it. Then let the data pick the model.

**OLIVIER:** And on Monday morning: turn on invocation logging. Sample 500 requests from your biggest slice. Have humans label 200 of them. Validate one judge. Within a week, you'll know your first safe cheap route.

> 🖥️ **SHOW** (Olivier): the intro slide with the QR code.

**LUCA:** Everything we drew today, the pipeline, the sample-size calculator, the demo code and the runbook, is behind this QR code.

**LUCA:** Let's go back to the parking lot first.

> 🎬 **ACTION**: answer parking-lot questions, then open questions until time. Prepared answers are in `outline-v5.md` ("Prepared answers to hard questions"). Photograph the final board.

---

## Timing cheat sheet

| Clock | Part | Speaking | If late |
|---|---|---|---|
| 0:00 | 1 Intro and problem | Luca (Olivier draws) | Cut to 4 min |
| 0:06 | 2 The idea | Olivier | — |
| 0:08 | 3 Evidence | Olivier | Cut to 7 min |
| 0:17 | 4 Floor and proof ⭐ | Luca → Olivier | **Never cut** |
| 0:26 | 5 Benchmark and savings | Olivier + Luca | — |
| 0:34 | 6 Runtime | Olivier | — |
| 0:40 | 7 Live demo | Olivier types, Luca narrates | **Never cut** |
| 0:47 | 8 AWS architecture | Olivier | Cut to 2 min |
| 0:50 | 9 Day 90 + who judges the judge | Luca (Olivier draws D7b) | Cut to 3 min: skip the failure-mode question, keep D7b short |
| 0:55 | 10 Close and Q&A | Luca + Olivier | **Never cut** |
