# Storyboard, 6 Nov slide list and open items — addendum to `outline-v6.md`

COM322 · *Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy* · Chalk talk · 60 min · **Level 300** (catalog: "300 - Advanced")
Wed 2 Dec 2026, 16:30–17:30 PT (= Thu 3 Dec, 01:30–02:30 Rome) · Caesars Forum, Level 1, Alliance 305 · 88 seats · not recorded, not replayable (catalog `replayable: false`)

**What this is:** an addendum to **`outline-v6.md`** (Luca's v6, commit `a38b4ae`). `outline-v6.md` stays the talk plan: talk track, drawings, demo, prepared answers. This file adds what v6 doesn't have yet:

1. a **[speaker mapping](#speaker-mapping-proposed--confirm-with-olivier)** for A/B (proposed),
2. a beat-by-beat **[Storyboard](#storyboard)** (34 rows) tied to v6's Parts 1–10 and timings,
3. the **[Slide list for the 6 Nov deck](#slide-list-for-the-6-nov-deck)** (11 main + 2 hidden backups),
4. **[Remaining parts / open items](#remaining-parts--open-items)**, with the contradictions found between `outline-v6.md` and the repo data, the number reconciliation, and logistics/deadlines.

Every number here was re-computed from `demo/data/*.json` and `demo/config.json` on 2026-10-29. Board numbers on d4, d5 and d7b are measured on the dev set (360 requests) and come from `REPORT.md`, `DECISIONS.md` and `demo/data/generic/report.md` (board update of 2 Nov); the other board figures are unchanged. **[VERIFY]** = check, **[DECIDE]** = Luca/Olivier decision. `outline-v6.md` was not modified.

---

## Speaker mapping (proposed — confirm with Olivier)

`outline-v6.md` keeps the A/B convention. Proposed mapping:

| v6 role | Person | Covers in v6 |
|---|---|---|
| **A**, "the decision-maker" | **Luca Bianchi**, Chief Technology and Innovation Officer, Associazione comPVter APS (as in the catalog) | Part 1 (lead), Part 4 first half (floor, blue marker), Part 5 honest moment, Part 7 narration, Part 9, Part 10; Q&A on business, governance and ops |
| **B**, "the builder" | **Olivier Leplus**, Senior Developer Advocate, AWS (Paris) | Draws d1, Parts 2, 3, 4 second half (proof), 5 (table + corrections), 6, 7 (drives the laptop), 8; Q&A on technical, stats, AWS and demo questions |

- **[DECIDE] Confirm with Olivier at DR1.** Olivier prefers live-coded demos with Strands. The demo was built and rehearsed on his M1 Pro (RUNBOOK paths), so he drives it. If he wants a live-coding moment, the cheapest slot is showing `route()` in `demo.py` (~10 lines: policy lookup, below T → fallback to Large) at the Part 6 → 7 handoff. Do it at most once, inside the demo's 7 minutes.
- Luca owns the **blue marker** (blue = human decisions only), which fits A drawing the floor in d4 and circling FLOOR/RULE at the close.

---

## Storyboard

One row per beat. The parts and times follow the **Timeline in `outline-v6.md`** (Parts 1–10, unchanged from v5.1). **SCREEN** = slide id (see the [slide list](#slide-list-for-the-6-nov-deck)), `LAPTOP` (Olivier's terminal) or `blank` (projector muted / black slide, so all eyes go to the board). **BOARD** = what gets added in that beat (dN.k = drawing N, stroke k as numbered in `board/dN-*.png`). L = Luca (A), O = Olivier (B).

| # | Time | Part | Speaker | SCREEN | BOARD (added) | What's said (one line) | Room | Transition cue |
|---|---|---|---|---|---|---|---|---|
| 1 | 0:00–0:01 | 1 Intro | L | S01 Title | (pre-drawn: title, 5 columns, empty d5 grid) | "The agenda says 'without losing accuracy'; our slide says 'within a measured quality budget'. By the end you'll see why that's the honest version." | — | L: "Who are we?" → S02 |
| 2 | 0:01–0:02 | 1 Intro | L, then O | S02 Speakers | — | 30 s each: name, role, why we care about this. | — | O: "Before we draw anything, a few questions for you." → S03 |
| 3 | 0:02–0:03 | 1 Hook | L | S03 Three questions | — | Three polls; "almost nobody knows their cheapest viable model's accuracy: that's this hour." Rules: interrupt us, long questions go on the parking lot. | ✋ 3 polls | L walks to the board side; O picks up the red marker |
| 4 | 0:03–0:05 | 1 Problem | L talks, O draws | S04 Hook (or blank [DECIDE]) | d1.1 red bar "100% → frontier"; d1.2 "to be safe?" | "It's not *safe*, it's *unknown*. And you pay frontier prices for 'what are your opening hours?'." | ❓ "What makes a request hard?" | — |
| 5 | 0:05–0:06 | 1 Problem | L, O writes | S04 | d1.3 "room guess: ~__%" (write the room's number) | "Keep that number. We'll come back to it in 20 minutes." | ❓ "What % of your traffic really needs the big model?" | Screen → blank; L: "So why doesn't everyone route?" → O |
| 6 | 0:06–0:08 | 2 Idea | O | blank | d2: router box, 3 arrows S/M/L with red $, big "?" | Tagline #1: "A router is an if-statement. Knowing which branch is safe is an eval problem." | — | O: "So the rest is about building the evidence." |
| 7 | 0:08–0:10 | 3 Evidence | O | blank | d3.1 prod logs → sample; d3.2 🔒 PII scrub | Real traffic, not synthetic prompts. Governance is part of the design; invocation logging is off by default. | — | — |
| 8 | 0:10–0:12 | 3 Evidence | O | blank | d3.3 slices FAQ │ Extract │ Reason | Decide per slice; no slices yet → use intents, or cluster and let humans name the clusters. | ❓ (optional) "How would you slice your traffic?" | — |
| 9 | 0:12–0:13 | 3 Evidence | O | blank | d3.4 split [select] [final test] | "Split now, or you'll fool yourself by picking the best of many tries." | — | — |
| 10 | 0:13–0:15 | 3 Evidence | O | blank | d3.5 rubric + judge ⚖ → pass/fail | Binary rubric a business person would sign; Bedrock Evaluations does model-as-a-judge. | — | — |
| 11 | 0:15–0:17 | 3 Evidence | O | blank | d3.6 blue stick figure "humans check the judge → count FALSE PASSES" | Judge biases: length, position, own family. Use a different family, shuffle, version the rubric. Optional 15 s real example (v6 Part 3): our first rubric failed a correct IBAN because its spaces were removed. | ❓ "Same model as candidate and judge?" | O hands the blue marker to L: "Who decides what 'good enough' is?" |
| 12 | 0:17–0:19 | 4 Floor | L | blank | d4.1 owner → box "FLOOR ≥ __%" (blue, empty) | "Everything on this board is automation except this box. It's a person, signing like an SLA." | — | — |
| 13 | 0:19–0:21 | 4 Floor | L | blank | write "≥ 90% ?" in the box; d4.2 "regulated → pinned to Large" | Floors differ per slice; some slices are never routed. | ❓ "Support bot: what floor for FAQ?" (2–3 answers) | L: "But how do we know a model is *above* the floor?" → O |
| 14 | 0:21–0:23 | 4 Proof | O | blank | d4.3 axis 60–100: Opus 72.5, best cell Sonnet 5.5 high 76.7 (Sol judge), floor 90 dashed, "nobody reaches it ✗" | "No model reaches 90% on our dev set (360 requests). A floor nobody reaches cannot drive routing." | ❓ "Floor 90, best model 76.7: what now?" | — |
| 15 | 0:23–0:26 | 4 Proof | O | blank | d4.4 big box "FLOOR = always-Opus medium": 72.5% Sol judge · 72.2% Opus judge · $3.81 / 360 req · p50 4.2 s · p95 9.3 s | The floor becomes the model you would have paid for; every candidate is compared with it, with a 95% CI. | — | O: "So which config matches Opus, and for how much less?" |
| 16 | 0:26–0:28 | 5 Table | O | blank | d5.1 fill pre-drawn grid: Sol judge / Opus judge (green), cost (red), vs always-Opus medium | "Each candidate is a model *plus its own prompt*." Real case (v6 Part 5): Nova Micro 13/30 FAQ with the generic prompt → 28/30 with its own. Batch inference is cheap but async, with no tools/caching. | — | — |
| 17 | 0:28–0:30 | 5 Table | O + L | blank | d5.1 IN-SAMPLE rows: a) per type (FAQ Sonnet low / extraction Sonnet high / reasoning + OOS GPT-6 Luna none) Sol +6.1 pp, Opus −4.2 pp [−7.5, −0.8], −79%; always Sonnet medium Sol +2.5, Opus −1.1, −65% | The two judges disagree on the same config: −79% looks free under Sol and costs 4 points under Opus. | ❓ "Which judge do you trust?" | O: "And chosen on one half, scored on the other?" |
| 18 | 0:30–0:31 | 5 Table | O, then L | blank | d5.2 OUT OF FOLD (nested CV): routed Sonnet medium @0.98, Opus judge +0.8 pp [−0.8, +2.5], −50% (circled); d5.3 bottom line; L draws an arrow from −50% back to the d1 room guess | "Opus quality at half the cost holds under the strict judge; −79% holds only under the lenient judge, in-sample." Dev set, 360 requests. | (callback to the room's guess) | — |
| 19 | 0:31–0:32 | 5 Honest | L | blank | — | "Under the strict judge, the −79% config is 4.2 points below Opus, and the CI excludes zero. The half-cost config is the one we can defend." | — | L: "Olivier, two corrections the experts here are waiting for." |
| 20 | 0:32–0:34 | 5 Corrections | O | blank | — | (1) The table assumes we know the slice; approve only after the whole runtime path runs on the test set. (2) $/acceptable answer, coverage, and the traffic mix drive the saving. | — | O: "So how does this run per request?" |
| 21 | 0:34–0:36 | 6 Runtime | O | blank | d6.1 request → router → policy → S\|M\|L → guardrails → answer | Route first: one model call plus a small router cost. | — | — |
| 22 | 0:36–0:37 | 6 Runtime | O | blank | d6.2 red "confidence low → fallback UP to L"; d6.3 dotted cascade S → check → ✗ → L | Cascade pays twice on escalation; combine: route first, cascade inside fuzzy slices. | — | — |
| 23 | 0:37–0:39 | 6 Runtime | O | blank | — (spoken) | The router is a model too: evaluate it. Options incl. Strands Decider (confidence with every decision). Fallback up, never down; pin risky slices; adversarial examples; agents = own slice. | ❓ "p95 budget 1 s: route or cascade?" | — |
| 24 | 0:39–0:40 | 6→7 | O, L | blank → LAPTOP warming | — | O pre-warms Decider (`uv run python router.py warm-up`) while L recaps d6 in one sentence. Tagline #2. | — | L: "Enough drawing. Let's run it." |
| 25 | 0:40–0:41 | 7 Demo | L | S05 Demo setup (20 s) → LAPTOP | — | "50 synthetic requests, three Bedrock models, a judge from a different family, and the policy that's on the board." | — | O: switches to the terminal |
| 26 | 0:41–0:42:30 | 7 Act 1 | O drives, L narrates | LAPTOP `demo.py act1` | (point at d6.2 fallback arrow) | FAQ 0.98 → Micro; EU-guarantee laptop question 0.80 → Sonnet; "hmm the thing from last week" 0.30 < 0.45 → fallback UP. "T came from labelled data." | — | L: "Now 50 requests, twice." |
| 27 | 0:42:30–0:43 | 7 Guess | L | LAPTOP (command typed, not run) | — | "Same 50 requests, twice. Left: everything to Sonnet. Right: the board's policy. How much cheaper? How much faster?" (v6 says "held-out"; see C-1) | ❓ Guess the saving (take 2–3) | O presses Enter |
| 28 | 0:43–0:46 | 7 Act 2 | O drives, L narrates | LAPTOP `demo.py act2` (S06 if live run fails) | — | Cost (−63% in rehearsal) → p50 (−72%, router time included) → p95 barely moves (−7%) by design → mix 29/12/9, 3 fallbacks → "why 63 and not the board's 79". Read the screen; don't recite rehearsal numbers. | (compare to the guesses) | L: "Olivier, what should they *not* believe?" |
| 29 | 0:46–0:47 | 7 Honesty | O, then L | LAPTOP (final table frozen) | — | O's three honesty lines (v6 Part 7: cached pass rate, 90% → 88%; synthetic requests + public prices; 50 proves nothing, 28/30 → lower bound 82%). L: "Run this on 500 requests from your own logs." | — | O: "So how do you build this in your account?" → S07 |
| 30 | 0:47–0:50 | 8 AWS | O | S07 AWS reference architecture | grey AWS labels under d6 (Decider on SageMaker/ECS, AppConfig, Bedrock, Bedrock Guardrails); d8 one line under d6: logs → S3+Athena → **human labels** → Bedrock Evaluations → benchmark (Step Functions) → new policy → **reviewed AppConfig deploy** | Decider is open weights, not a managed Bedrock model [VERIFY before re:Invent]; why not Intelligent Prompt Routing; caching/batch/distillation stack. | ❓ "Where would this break in your account?" | O: "Day 1 is easy. Luca, day 90?" → screen blank |
| 31 | 0:50–0:53 | 9 Day 90 | L | blank | d7.1 observe → drift? → re-benchmark (shadow) → reviewed rollout; red "alarm → automatic rollback" | Observe per slice, drift triggers, shadow, gradual rollout with AppConfig, rollback on alarm. | — | — |
| 32 | 0:53–0:55 | 9 Day 90 | L | S08 Day 90 (as the photo slide) | d7.2 "versions: data · rubric · judge · model+prompt · policy" | "Every routing decision traces back to the evidence that approved it. That's your audit answer." | ❓ "Name a failure mode we haven't covered." (to the parking lot) | L: "Let's close." → S09 |
| 32b | 0:53–0:55 (takes beat 32's room time) | 9 Who judges the judge? | O draws, L asks | blank | d7b (column 5, under d7): route = routed Sonnet medium @0.98 (the d5 headline): Decider → Sonnet 5.5 medium $$ (FAQ, reasoning, out-of-scope; extraction when the Decider's confidence ≥ 0.90) / Opus 5.5 medium $$$ (extraction with confidence < 0.90) → answer → two judges, GPT-5.6 Sol and Opus 5.5, on every answer; agree 86.3% (kappa 0.69); out-of-scope only 63.4% (kappa 0.27), OOS answers passed Sol 49.9% vs Opus 13.3%; grey notes: 0.98 is the per-type quality target vs Opus, not a confidence cut; Nova Micro dropped (Opus passed 16.7% of its answers on the 42 misrouted FAQs); red "judge cost counts in total cost". Dev, 360 requests. | "Who judges the judge, and who pays for the judging?" Two judges from two families; where they disagree is where the routing errors are. Judge cost inside total cost. Never "guaranteed". | ❓ "Answering or checking the answers: which costs more per day?" (replaces beat 32's failure-mode question if late) | L: "Let's close." → S09 |
| 33 | 0:55–0:57 | 10 Close | L | S09 Takeaways | blue: circle FLOOR (d4.1) and "FLOOR = always-Opus medium" (d4.4) | Three answers + the one takeaway (tagline #3) + "Monday morning: turn on invocation logging, sample 500, label 200, validate one judge." | — | → S10 |
| 34 | 0:57–1:00 | 10 Q&A | L + O | S10 Resources/QR → S11 Thank you + survey | (photo of the final board = board-plan with d1–d8 and d7b filled) | "The demo code, runbook and board drawings are behind this QR." Clear the parking lot, open questions. "Please fill in the session survey." | Open questions | Time's up: S11 stays on |

**34 beats + 32b.** Screen time: about 10 minutes on slides, about 7 on the laptop, the rest blank. The board is the main medium; the screen supports the open and the close, carries the demo, and holds the AWS slide for photos.

---

## Slide list for the 6 Nov deck

Use the **official re:Invent 2026 template** (SharePoint link in `talk-brief.md`). Chalk-talk minimal: **11 main slides + 2 hidden backup slides**. The agenda title can't change; slides only *add* the precise subtitle. All visuals come from files already in this repo. **Due 6 Nov** (non-launch-dependent deadline; 13 Nov only applies to launch-dependent sessions [VERIFY which applies]).

| id | Title | Content (bullets) | Visual source | Speaker-notes line |
|---|---|---|---|---|
| **S01** | Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy | • Subtitle: **"Cut costs within a measured quality budget"** • COM322 · Chalk talk · Level 300 • Luca Bianchi · Olivier Leplus | Template title layout (no image) | "The agenda says 'without losing accuracy'; this subtitle is the honest version of the same promise." |
| **S02** | Your speakers | • **Luca Bianchi**, Chief Technology and Innovation Officer, Associazione comPVter APS • **Olivier Leplus**, Senior Developer Advocate, AWS [VERIFY exact title/photo with Olivier] • [DECIDE] AWS Hero badge for Luca if the template has one | Headshots (Heroes photo set / Olivier's) | "30 seconds each: who we are and why we care about routing." |
| **S03** | Three questions for this hour | • What does "acceptable" mean? → KPI, judge, floor • What proves a cheaper model is acceptable? → benchmark + lower bound + end-to-end test • How does production stay acceptable? → runtime, monitoring, rollback • Chalk talk: interrupt us; long questions → parking lot | Text only | "Show of hands first: who runs LLMs in production? All traffic to one model? Knows the accuracy of their cheapest viable model?" |
| **S04** | "To be safe"? *(optional hook, [DECIDE])* | • 100% of traffic → frontier model • Never measured • *What % of your traffic really needs it?* | `board/d1-problem.png` (or a plain single question on the slide) | "If we keep it, it only holds the question while Olivier draws d1. Otherwise go blank." |
| **S05** | Demo setup | • 50 **synthetic** support requests: 30 FAQ · 12 extraction · 6 reasoning · 2 ambiguous • Small = Amazon Nova Micro (own prompt) · Medium = Claude Haiku 4.5 · Large = Claude Sonnet 4.5 (Amazon Bedrock, us-east-1) • Judge: a different model family, binary rubric v2 • Router: Strands Decider 2B (local) · threshold T = 0.45 • Policy: FAQ → Small, Extraction → Medium, Reasoning → Large (pinned), low confidence → Large • Public on-demand prices as of 2026-10-15 [VERIFY] | Text + small d6 crop (`board/d6-runtime.png`) | "Cost and latency are live; the pass rate is cached from the judge run before the talk." |
| **S06** | Demo: all-Large vs routed (rehearsal recording) | • Backup only, shown if the live run fails • Cost −63% · p50 −72% (router time included) · p95 −7% • Pass rate (cached) 90% → 88% • Micro 29 · Haiku 12 · Sonnet 9 (3 fallbacks) • 50 synthetic requests, public prices; not a production claim | `demo/data/act2-final.png` | "This is a replay of our rehearsal run of 15 October. Same code, same requests." |
| **S07** | Reference architecture on AWS | • Runtime: request → router (Decider on SageMaker / ECS / EKS, or a classifier) → policy (AWS AppConfig) → Amazon Bedrock S/M/L → Amazon Bedrock Guardrails • Low confidence → fallback **up** • Offline loop: invocation logs → S3 + Athena → **human labels** → Bedrock Evaluations → benchmark (Step Functions) → new policy → **reviewed AppConfig deployment** • Blue = a human decides | `board/d6-runtime.png` + `board/d8-aws-offline.png` (redraw in AWS icons [DECIDE]) | "Decider is open weights, not a managed Bedrock model as of Oct 2026 [VERIFY right before re:Invent]." |
| **S08** | Day 90: stay inside the floor | • Observe: pass rate per slice, fallback rate, coverage, p95, $ per acceptable answer (CloudWatch) • Drift triggers → re-benchmark in shadow • Gradual rollout, automatic rollback on alarm • Versions: data · rubric · judge · model+prompt · policy | `board/d7-day90.png` | "Shown after the board version so people can photograph it." |
| **S09** | Takeaways | • Measure first. A human sets the floor. Prove each cheap route clears it (**lower bound ≥ floor**). Then let the data pick the model. • "Without losing accuracy" = every slice above its floor, not identical averages • Monday: turn on invocation logging · sample 500 requests · label 200 · validate one judge | Text (d4 "FLOOR = always-Opus medium" box as an accent, optional) | "Say the one takeaway slowly; it's the third time the tagline comes back." |
| **S10** | Resources | • Reference repo: demo, runbook, board drawings **[Luca to supply URL]** • QR code **[placeholder]** • Strands Decider (Hugging Face) · Bedrock Evaluations · Bedrock pricing page [links VERIFY] | QR image (generate once the URL exists) | "Everything we drew today is behind this QR." |
| **S11** | Thank you | • Luca Bianchi · Olivier Leplus (contact / social handles [DECIDE]) • Please complete the session survey in the AWS Events app | Template thank-you/survey layout | "Leave this up during Q&A." |
| *X1 (hidden)* | Backup: decision table (dev, 360 requests) | • d5 complete: in-sample config a) Sol +6.1 / Opus −4.2 pp at −79%; always Sonnet medium +2.5 / −1.1 pp at −65%; out of fold routed Sonnet medium @0.98 Opus +0.8 pp at −50% | `board/d5-table.png` | "Only if the whiteboard is unusable or the room is too big to read it." |
| *X2 (hidden)* | Backup: floor (dev, 360 requests) | • FLOOR ≥ 90%? nobody reaches it (best cell 76.7%) • FLOOR = always-Opus medium: 72.5% Sol / 72.2% Opus, $3.81 per 360, p50 4.2 s / p95 9.3 s | `board/d4-floor.png` | "Same: board backup only." |

Notes for the deck:
- Every slide id in the storyboard (S01–S11) appears above. X1/X2 are hidden and only used if the board fails.
- No customer logos, no company pitches, no "~80%" anywhere in the deck.
- If the reviewers want an "agenda" slide, S03 is it.
- [DECIDE] Act 1 has no backup image yet. Either take a screenshot of `demo.py act1` at DR2 and add it as S06b, or skip Act 1 when offline (the RUNBOOK already says so).

---

---

## Remaining parts / open items

Legend: ✅ **resolved** (the repo already decides it) · 🟡 **[DECIDE]** for Luca/Olivier · 🔵 **[VERIFY]** · ⚠️ **contradiction** between `outline-v6.md` and the repo data.

### A. Contradictions between `outline-v6.md` and the repo data

Every item below was checked against `demo/data/` and `demo/config.json`. Suggested fixes are for Luca to apply in v6 (this addendum doesn't edit v6).

| id | Where in `outline-v6.md` | What v6 says | What the repo data says | Suggested fix |
|---|---|---|---|---|
| C-1 ⚠️ | Part 7 guess line ("Same 50 held-out requests"); also the `act2-final.png` title from `demo.py` | The 50 demo requests are "held-out" | `benchmark.py`, `calibrate.py` and `demo.py` all read the same `data/final_test_50.jsonl`. The policy, the threshold T and the live run all come from the same 50 requests. They are not held out. | Say "the same 50 synthetic requests". Add to honesty line 2: "we benchmarked, calibrated and ran on the same 50, so this shows the mechanics, not a held-out proof". [DECIDE] whether Olivier changes the "held-out" label in `demo.py` before the re-record. Prepared answer #14 ("a few hundred held-out examples") is fine. |
| C-2 ⚠️ | Header, line 3 | "Level 300–400" | Catalog (`com322.json`): **"300 - Advanced"** | Change to "Level 300". |
| C-3 ⚠️ | Part 7 safety checklist; prep checklist | Router "~270 ms median warm, ~290 ms in the Act 2 run" / "~270–290 ms" | No data file has a 270 ms median. `recorded_run.json` (Act 2): median **291 ms** (p95 ≈ 413, range 263–453 ms). `router_decisions.json` (calibration): median ≈ 283 ms, p95 ≈ 373 ms. The ~270 ms comes only from RUNBOOK §2 prose. The ~410 ms in RESUME was a single early smoke-test call. | Use **291 ms** (the number on the backup screen) as canonical: "~290 ms on this laptop". Drop 270 from v6 and RUNBOOK §2/§3 at the next demo pass. |
| C-4 ⚠️ | Prepared answer #13 | "The gap is **mostly** the reasoning slice … the routed run lost one request out of 50" | Routed run failures (6): FAQ #9 and #24 (Micro), extraction #33 (Haiku), reasoning #45, #46, #48 (Sonnet). Reasoning is **half** the failures (3 of 6), not "mostly". All-Sonnet failures (5): FAQ #4, extraction #33, reasoning #45, #46, #48. Net −1 (45 → 44) is correct: routing lost #9 and #24 and gained #4. | "Half of the misses are the reasoning slice, which is pinned to Sonnet anyway (Sonnet passed 3 of 6). Net, routing lost one request out of 50: two FAQs Micro missed, one FAQ Sonnet missed that Micro got right." |
| C-5 ⚠️ | Part 4 sizing line ("clustered bootstrap. It's in the repo."); Part 10 ("pipeline, sizing calculator, demo code, runbook … behind this QR") | The repo contains a clustered bootstrap and a sizing calculator | Neither exists in the repo (only `demo/`, `board/`, `make_drawings.py`, the outlines) | [DECIDE] Build a small `sizing.py` (Wilson lower bound + n needed) before the repo goes public, or drop "it's in the repo" / "sizing calculator" from v6. |
| C-6 ⚠️ | Part 1 rule "every slice stays above its floor" vs the demo | Implied for the demo too | Reasoning slice: Micro 1/6, Haiku 4/6, Sonnet 3/6. **No model clears 90%**, so the slice is pinned, not "above the floor". Routed slices are above 90% on point estimates only: FAQ Micro 28/30 = 93% (lower bound ≈ 82%), extraction Haiku 11/12 = 92%. | Say "every *routed* slice clears the floor on point estimates; reasoning has no safe cheap route, so it's pinned to the strongest model". v6 answer #13 already hints at this. |
| C-7 | Part 6 Decider README claim ("confidence ≥ 0.9 → ~95%") | Quoted from the README | Not in the repo; v6 already marks it [VERIFY] | Keep [VERIFY] until someone re-reads the README. |
| C-8 | Part 7 honesty line 1 ("judging 100 answers live") | 100 answers | The run uses 100 answers (2 lanes × 50); the benchmark judged 150 (50 × 3 tiers) | OK as is: the line is about the run. |
| C-9 | Prep checklist "Free disk space (~2.5 GB left)" | 2.5 GB | RESUME says both "~2.5 GB free" and "~7.8 GB free" | Check on the laptop at DR2. |

All other v6 numbers match the data: cost $0.1084 → $0.0403 (−63%), p50 3.68 → 1.04 s (−72%), p95 8.25 → 7.69 s (−7%), cached pass rate 90% (45/50) → 88% (44/50), Micro 29 / Haiku 12 / Sonnet 9, 3 fallbacks (#26 FAQ at 0.447; ambiguous #49 at 0.30, #50 at 0.23), 48/48 router accuracy, T = 0.45, Micro FAQ 13/30 → 28/30, lower bound 82%, IBAN story (request #38: Haiku and Sonnet failed under rubric v1 "because the spaces were removed", pass under v2). Extra facts available for the IBAN story: **46 of 150 verdicts flipped** from rubric v1 to v2 (40 fail → pass, 6 pass → fail). Nuance on the Micro story: the tuned prompt made Micro *worse* on extraction (10/12 → 7/12). That's harmless because extraction goes to Haiku, but don't claim the tuned prompt is better across the board.

### B. Content decisions

| id | Item | Status | Resolution / what's needed |
|---|---|---|---|
| O-1 | "~80% cost reduction" in the catalog abstract | ✅ | Not claimed (decision 2026-10-15; v6 answer #6). On stage only measured demo numbers: cost −63%, p50 −72%, p95 −7%, router 291 ms, Micro 29 / Haiku 12 / Sonnet 9, 3 fallbacks. The board's d5 shows measured dev figures (−79% in-sample under Sol only, −50% out of fold under Opus); "~80%" is still not on any slide. |
| O-2 | "Without losing accuracy" | ✅ (+ C-6) | It means every slice stays above its floor, with high-risk slices pinned. Verified: the demo's cached average is 90% → 88% (45/50 → 44/50); the board's d5 shows the dev config comparison vs always-Opus under both judges. Both are said out loud. |
| O-3 | Synthetic 50-request set vs "harvest a production eval dataset" in the abstract | 🟡 | Make it explicit: S05/S06 say "synthetic". Proposed extra prepared answer for v6: *"Is the abstract's production dataset what you used?"* → "The method starts from production logs, as on the board. The demo uses 50 synthetic requests, because we can't put real customer traffic on a screen." |
| O-4 | Agenda title locked | ✅ | S01 subtitle: "Cut costs within a measured quality budget" (v6 Part 1). |
| O-5 | Level | ⚠️ → C-2 | 300. |
| O-6 | Held-out wording | ⚠️ → C-1 | **Option A (recommended, zero code):** say "same 50" plus the honesty line. **Option B:** create a separate selection set and re-benchmark/re-calibrate before DR2. |
| O-7 | Router latency | ⚠️ → C-3 | Canonical: 291 ms median. |
| O-8 | Reference repo link + QR | 🟡 Luca | Placeholder on S10. The repo must be public and clean before the QR goes on a slide: RUNBOOK uses the local path `/Users/oleplus/...`, `Talk.md` is an empty file, and C-5 promises things the repo doesn't have. [VERIFY] whether the deck can be updated after 6 Nov. |
| O-9 | Speaker names/titles on S01/S02 | 🟡 | Luca: "Chief Technology and Innovation Officer, Associazione comPVter APS" (catalog). Olivier: "Senior Developer Advocate, AWS" [VERIFY exact title + headshot with Olivier]. [DECIDE] Hero badge, social handles. |
| O-10 | Bedrock prices | 🔵 | `config.json` prices come from secondary trackers, dated 2026-10-15: Nova Micro $0.035/$0.14, Haiku 4.5 $1/$5, Sonnet 4.5 $3/$15 per 1M in/out tokens. Verify on aws.amazon.com/bedrock/pricing, update `price_date`, re-run Act 2, re-run `snapshot.py` (S06). |
| O-11 | RESUME unchecked items: `demo.py act1` test; Act 2 re-record with Decider; RUNBOOK §3 expectations + §5 numbers | 🟡 Olivier | RESUME's own notes already show Act 1 tested (0.98 / 0.80 / 0.30) and Act 2 recorded with Decider (2026-10-15 16:05), so the boxes look stale. At DR2: run `act1` + `act2`, keep a good `recorded_run.json`, re-snapshot, fix RUNBOOK §2/§3 (270 → 291 ms). |
| O-12 | Part 7 talk track with real numbers, Nova-Micro-prompt story, judge-rubric story | ✅ | Done in Luca's v6. The stories sit in Part 3 (IBAN, optional 15 s) and Part 5 (Micro 13/30 → 28/30); the storyboard follows that placement (rows 11, 16). The data supports both (see section A). |
| O-13 | A/B speaker mapping + live-coding moment | 🟡 Olivier | See [Speaker mapping](#speaker-mapping-proposed--confirm-with-olivier). Confirm at DR1. |
| O-14 | Hook slide S04 | 🟡 | Keep it, or go blank so the board gets full attention (recommended: blank). |
| O-15 | Act 1 backup image | 🟡 | Capture `demo.py act1` at DR2 as S06b, or accept "skip Act 1 when offline" (RUNBOOK §4). |
| O-16 | Board matrix / traffic mix (d5) | ✅ | Replaced on 2 Nov by the measured dev comparison vs always-Opus medium (Sol and Opus judges, in-sample vs out of fold). |
| O-17 | Decider managed availability; Intelligent Prompt Routing scope | 🔵 | Re-check the week before re:Invent (Part 8, S07 notes). |
| O-18 | Missing prepared answer: "Haiku beat Sonnet on reasoning (4/6 vs 3/6), so why pin Sonnet?" | 🟡 | Proposed: "On 6 requests that difference is noise. Neither clears 90%, so the slice is high-risk and pinned to the strongest model, maybe with human review." |
| O-19 | Judge cost and judge independence (DISCUSSION.md, DECISIONS.md 15–21) | 🟡 | Added 2026-10-31 as a Part 9 discussion segment in `outline-v6.md` and `script.md`, with Drawing 7b and prepared answers 15–20. [DECIDE] after the real run which of the three stories is told; [DECIDE] whether S08 gets a d7b crop or a separate slide with the agreement rate per request type and the answer-vs-judge cost split [YOUR DATA]. |

### C. Logistics and deadlines (Rome time unless stated)

| When | What | Owner | Notes |
|---|---|---|---|
| **Mon 2 Nov** | **DR1: structure run** with Veliswa Boya | Luca + Olivier | Aim for Monday: Veliswa is busy Wed 4 Nov. Walk through the storyboard + slide list; confirm the speaker mapping (O-13), S04 (O-14), C-1…C-6. [VERIFY slot/invite] |
| by Thu 5 Nov | Speaker hotel rate deadline | Luca | Hotel booked via Heroes/Cvent (The Venetian); the extension to 28 Nov – 4 Dec was requested but isn't confirmed [VERIFY]. |
| before 6 Nov [DECIDE date] | **DR2: full run, both speakers**, demo + timer | Luca + Olivier | Live Act 1 + Act 2, re-record, re-snapshot S06, Act 1 screenshot (O-11, O-15), photograph the board. |
| **Fri 6 Nov** | **Deck due**: S01–S11 + X1/X2 on the official 2026 template | Luca | The talk brief says 6 Nov is the deadline for non-launch-dependent sessions ("likely applies"); 13 Nov is for launch-dependent sessions [VERIFY]. |
| Nov [DECIDE date] | **DR3: polish** (timing, transitions, Q&A drill) | Luca + Olivier | Prices (O-10) and repo/QR (O-8) done by then. |
| ASAP | Olivier missing from the catalog listing (catalog lists only Luca) | Luca → **Paxton Hall** (halpaxto@amazon.com) | Ask to add Olivier as co-speaker. Nothing sent from here. |
| week of 23 Nov | Re-check Decider/Bedrock launches + prices | Olivier | O-10, O-17 |
| Sat 28 Nov | Travel LIN → LHR → LAS (arrive 18:50 PT) | Luca | |
| Sun 29 Nov | Onsite; speaker ready rooms open | both | Room check: whiteboard size, flip chart, 2 speaker mics + audience mic, screen, laptop connection. |
| Tue 1 Dec (evening) | Private Heroes event | Luca | |
| **Wed 2 Dec, 16:30–17:30 PT** (= **Thu 3 Dec, 01:30–02:30 Rome**) | **COM322**, Caesars Forum L1 Alliance 305, 88 seats | both | Not recorded or replayable, so the board photo, S07/S08 and the repo QR are what attendees take home. Arrive ≥ 30 min early to pre-draw the board. |
| Fri 4 Dec | Return flight 20:55 PT, lands Milan 5 Dec | Luca | |

**Draft email to Paxton Hall (NOT sent; Luca to approve and send):**
> **To:** halpaxto@amazon.com · **Subject:** COM322: please add Olivier Leplus as co-speaker in the catalog
> Hi Paxton, the COM322 catalog entry ("Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy", Wed 2 Dec 16:30 PT, Alliance 305) lists only me. Olivier Leplus (Senior Developer Advocate, AWS) is co-presenting. Could you add him as a speaker, or point me to who can? Thanks, Luca

---

## Changelog

- **2026-10-29: storyboard-v6 (this file).** Addendum to Luca's `outline-v6.md` (`a38b4ae`), which isn't modified. Adds the proposed A/B → Luca/Olivier mapping; a 34-beat storyboard (time, part, speaker, screen, board d1–d8, what's said, room interaction, transition cue) following v6's Parts 1–10 timings and story placement; the 11-slide + 2-backup list for the 6 Nov deck; the open items (18 items: resolved / [DECIDE] / [VERIFY]); 9 contradictions between v6 and the repo data with suggested fixes; logistics/deadlines up to 2 Dec; a draft (unsent) co-speaker request to Paxton Hall.
- **2026-10-31: judge segment.** Beat 32b and open item O-19 added: "Who judges the judge? What does judging cost?" (Part 9), board Drawing 7b `board/d7b-judge.png` in column 3 under d5. Talk track in `outline-v6.md` Part 9 and `script.md` Part 9.
- **2026-10-31: board redraw.** All drawings regenerated in one style (1600×900, embedded Kalam font); board plan now has five columns in talk order (d7b in column 5 under d7, d8 under d6). Drawing content unchanged except: d3 adds "other family than the candidates" under the judge; d8 is titled "Drawing 8" and drawn on two rows; d4/d5 captions say "illustrative numbers".
- **2026-11-02: board findings.** d4, d5 and d7b redrawn with measured dev figures (360 requests): d4 shows that no model reaches the 90% floor and sets the floor at always-Opus medium; d5 compares configs vs always-Opus under both judges, in-sample vs out of fold; d7b drops Nova Micro and the uncertainty filter, routes as routed Sonnet medium @0.98 (Sonnet medium; extraction below 0.90 Decider confidence → Opus medium) and shows the Sol vs Opus agreement. Beats 13–19, 32b, 33, S09 visual, X1/X2, O-1, O-2 and O-16 updated to match.
