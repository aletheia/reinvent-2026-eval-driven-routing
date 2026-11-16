# Design: eval-driven model cascade (Haiku → Sonnet → Opus) for COM322

Status: **DESIGN ONLY, NOT RUN.** Written 16 Nov 2026 for Luca's request (relayed by TalksBot):
"explore also this approach", meaning Kiro's model cascading ([kiro.dev/blog/model-cascade](https://kiro.dev/blog/model-cascade/),
6 Nov 2026), rebuilt outside Kiro and driven by evals. Writing this cost **$0**: no Bedrock or other AWS call was made.
Every number below comes from committed repo data or `demo/config.json` price tables, and each one names its source.
Anything not measured is labelled **ESTIMATE** or **ASSUMPTION**. The reproducible projection is
`demo/cascade_estimate.py`, which writes `demo/data/estimate.cascade_arc.{json,md}`. It uses only the standard library
and never imports `models.py` or boto3.

Any paid run needs Luca's own go-ahead and a cost cap. ARC (PR #10) remains the priority.

---

## 0. What Kiro does, and what we keep

From the Kiro post:

- Every session starts on an **efficient initial model**.
- An **independent model** reviews the trajectory **in the background (asynchronously)**. The working model never
  grades its own progress.
- If the check sees the session has stopped making efficient progress (going in circles, redoing work), it **hands off**
  to a more capable model. The handoff carries "the crux of the work so far". Handoffs only go up.
- Kiro measured on DeepSWE v1.1, internal harness, 3 runs:
  - initial model alone: 63.96% ± 2.70 pass@1
  - cascade: 69.37% ± 1.56
  - capable model alone: 70.57% ± 2.08
  - 80.48% of task runs finished without a handoff, 19.52% were handed off.
  - These are Kiro's numbers on a different benchmark. Below they serve only as a *scenario* for the escalation rate,
    never as a prediction.

What we keep:

- Start cheap, check independently, escalate upward only, log every handoff.
- The escalation threshold is **chosen on dev data and then frozen**, the same way plan D froze the router. Kiro's check
  is a product heuristic. Ours is a measured signal with a threshold and a hash.

What we have to change for single-shot benchmarks:

- In ARC, SQuAD and IFEval there is no trajectory to watch while work continues. The answer *is* the work. So the check
  cannot run "in the background": it sits **between the answer and its release** (answer → verify → escalate). That
  adds a sequential latency penalty, quantified in §2.4.

## 1. The cascade on the frozen setup

### 1.1 Fixed parts (no per-task tuning)

| Part | Value | Source |
|---|---|---|
| System prompt | `generic_matrix.system_prompt`, unchanged (sha256 `79cf0f41…a3fa6`) | `config.json`, `data/generic/heldout_v2.headline.frozen.json` |
| Task wrapper | dataset builder's wrapper, unchanged (ARC: options + `End with one line: 'Final answer: <letter>'`) | `DATASETS-arc.md` §1 |
| Tier 1 | Claude Haiku 4.5, thinking **off**, `global.anthropic.claude-haiku-4-5-20251001-v1:0`, $1.00 / $5.00 per 1M, maxTokens 1500 (`max_tokens_by_level.off`) | `config.json generic_matrix.models[haiku-4.5]` |
| Tier 2 | Claude Sonnet 5.5 medium, `global.anthropic.claude-sonnet-5-5`, $2.00 / $10.00, maxTokens 6000 | frozen router cell `sonnet-5.5:medium` |
| Tier 3 | Claude Opus 5.5 medium, `us.anthropic.claude-opus-5-5`, $4.40 / $22.00, maxTokens 6000 | frozen router cell `opus-5.5:medium` |
| Check model (default) | DeepSeek V3.2, `deepseek.v3.2`, $0.62 / $1.85, maxTokens 1200 | `config.json cross_family_check` |
| Check model (cheaper candidate) | GPT-6 Luna, `global.openai.gpt-6-luna`, $0.10 / $0.50 | `config.json small_candidates` |

> **Decision needed from Luca (Haiku).** `config.json _models_note` records "Luca's decision 2026-10-31: … No Haiku" for
> the held-out/dev pipeline. TalksBot's brief names Haiku/Sonnet/Opus tiers, but only Luca's own words can reopen that,
> so a Haiku tier needs his explicit ok. Haiku 5.5 (`global.anthropic.claude-haiku-5-5`, $0.10 / $0.50) is listed as
> `needs_access` in `small_candidates`, so it cannot be used without an access agreement, which is also Luca's call.
> Haiku 4.5 is `invocable` and has measured dev-matrix data (360 answers per level), so this design uses it.

### 1.2 Control flow

```
item ─► T1 Haiku answers ─► structural check ─fail─────────────────────────┐
                                  │pass                                     │
                                  ▼                                         ▼
                       independent check c1 = P(correct)    ──c1 < τ1──► T2 Sonnet answers (fresh, §1.5)
                                  │c1 ≥ τ1                                  │
                                  ▼                                structural check + check c2
                             release T1 answer                              │ c2 < τ2 ─► T3 Opus answers ─► release
                                                                            │ c2 ≥ τ2 ─► release T2 answer
```

- There is no check after Opus, because it is the last tier.
- Escalation is one-way and capped at one step per tier, so an item makes at most 3 answer calls and 2 check calls.

### 1.3 Escalation signals compared

| Signal | Measurable? | Cost per check (ARC, mean tokens) | Independent of worker? | Generic across datasets? | Verdict |
|---|---|---|---|---|---|
| **Structural / format check** (ARC: `Final answer: <A–E>` parses and is one of the shown options; `stop != max_tokens`; IFEval: response is non-empty and not truncated; code: parses, imports, runs) | yes, deterministic | **$0** | yes (code, not a model) | yes, as a parser per answer *format* (not per dataset) | **always on, first gate** |
| **Independent cheap judge** (different family reads question + answer, returns `VERDICT: PASS/FAIL` and `CONFIDENCE: 0–100`; same generic check prompt everywhere) | yes; confidence is a scalar we threshold; on dev its AUROC and agreement with ground truth are measurable | DeepSeek V3.2 ≈ **$0.00046** on a Haiku answer; GPT-6 Luna ≈ **$0.000087** (ESTIMATE, §4) | yes (Kiro's key property) | yes | **recommended default** |
| Small-model uncertainty / logprobs | **No for these tiers.** The Bedrock Converse API has no standard logprob field; it is model-specific via `additionalModelRequestFields`, and the Anthropic Messages API exposes no logprobs ([Converse API ref](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_Converse.html)). Verbalised self-confidence is possible but is the worker grading itself. | $0 extra tokens if verbalised | **no** | yes | rejected (not available / not independent) |
| Self-consistency over k samples (Haiku, majority agreement) | yes | k × Haiku ≈ 3 × $0.00104 = **$0.0031** for k=3 (ESTIMATE) | partly (same model) | yes, needs a per-format answer equality | rejected for ARC: alone it costs more than always-Sonnet ($0.00175 measured) |
| Tests as verifier (code) | yes, pass/fail per test | $0 model cost (sandbox time only) | yes | code only | **default for BigCodeBench**, with the leakage rule in §3.3 |

**Recommended default:** a **structural gate followed by an independent cross-family check**, thresholded on the
check's confidence that the answer is correct. Why:

- It is the only signal that is measurable, independent of the worker (Kiro's core safety property), available on
  Bedrock for our tiers, and generic across all four datasets with the same prompt.
- The structural gate catches free failures (no parseable answer, truncation) before paying for a check.
- Logprobs are unavailable, and self-consistency is dominated on cost.

**Picking the check model (on dev only):**

- Gate: dev agreement with ground truth (on Haiku's answers) ≥ **0.85**, the repo's existing
  `dynamic_router.agreement_gate.min_agreement`, with n ≥ 20.
- Among candidates that pass the gate, pick the cheapest, then freeze it.
- DeepSeek V3.2 is the prior default because it is already the repo's cross-family check (a third family,
  `invocable`, priced). GPT-6 Luna is ~5× cheaper per check (ESTIMATE, §4) and changes the economics (§4.3).
- For ARC no final judge exists, so OpenAI-family self-preference is not an issue. Where an OpenAI judge scores
  (SQuAD/IFEval free text), keep DeepSeek, per the `cross_family_check` rule.

### 1.4 Threshold: tuned on dev, frozen with a hash

- **Grid:** τ1, τ2 ∈ {0.50, 0.60, 0.70, 0.80, 0.90, 0.95} on check confidence/100 (a FAIL verdict counts as
  confidence 0).
- **Tuning data (dev only):**
  - New: Haiku answers on the dev items, plus check verdicts on those Haiku answers and on the *existing* dev Sonnet
    answers.
  - Reused: the dev Sonnet/Opus answers already collected. This is allowed on dev and is not reuse on held-out.
  - Every (τ1, τ2) is then simulated offline at $0.
- **Rule (pre-registered here):** pick the (τ1, τ2) with the lowest dev cost per item such that dev cascade
  accuracy ≥ dev always-Sonnet accuracy. Ties go to the higher τ (safer).
- **Power caveat:** ARC dev is 40 items, and dev Sonnet got 39/40 (Wilson 95% 87.1–99.6%), so ARC alone can barely
  tune anything. Proposal: tune **one generic (τ1, τ2)** on the **pooled dev sets** of all datasets in scope (ARC 40
  now; SQuAD/IFEval/BigCodeBench dev later). That is more data and still one generic setting, not per-dataset tuning.
  For an ARC-only first run, τ comes from ARC dev and is flagged as underpowered.
- **Freeze** into `demo/data/cascade/cascade.frozen.json` before any held-out call. Contents:
  - tier ids and request shapes
  - check model id, check prompt sha256, τ1, τ2
  - structural rules version
  - system prompt sha256
  - the frozen router hash it is compared against (`201743fe…f024c27`)
- `cascade_config_sha256` = sha256 of the canonical JSON, the same `config_hash` convention as
  `heldout_headline.py`. A `verify` step recomputes it, and a held-out collect refuses if it differs.

### 1.5 Handoff payload ("summary of progress")

Defined as one JSON object, always written to the audit log:

```json
{"item_id": "...", "from_tier": "haiku-4.5:off", "to_tier": "sonnet-5.5:medium", "step": 0,
 "prior_answer_final": "C", "prior_answer_text_sha256": "...", "structural": {"parsed": true, "truncated": false},
 "check": {"model": "deepseek.v3.2", "verdict": "FAIL", "confidence": 0.41, "reason": "<= 300 chars"},
 "progress_summary": null}
```

- **Single-shot (ARC, SQuAD, IFEval): the payload is logged but NOT shown to the next tier.**
  - The next tier gets exactly the original prompt, so the frozen generic prompt is unchanged.
  - Escalated answers stay comparable to the always-Sonnet / always-Opus arms, and nothing anchors on a wrong answer.
  - A "show prior answer + check reason" variant is a dev-only ablation, never the default.
- **Multi-step (BigCodeBench):** `progress_summary` is filled. See §3.2.

## 2. Held-out evaluation

### 2.1 Arms

These are the same arms as plan D/ARC, with a new arm added:

| Arm | Answers |
|---|---|
| **cascade** (new) | its own held-out answers, all fresh calls |
| always-Opus | existing ARC held-out records |
| always-Sonnet | existing ARC held-out records |
| routed (current router) | from the rerun Luca already asked for |

- Each item runs once per arm on held-out.
- Same `--heldout-authorised --confirm LUCA-AUTHORISED-HELDOUT-ONCE` guard.
- `models.check_budget()` stays on, plus a per-arm `--cap-usd`.

### 2.2 Metrics

- **Accuracy:** exact match via `scorers_v2.score_letter` for ARC, with **Wilson 95%** CI (`arc_run.wilson`), overall
  and by Easy/Challenge.
- **Paired bootstrap** (2000 resamples, as in `arc_run.analyse`) of cascade − each baseline, for accuracy and for cost
  per item.
- **Proposed non-inferiority criterion** (a proposal, for Luca to accept or change before the run): the 95% paired
  bootstrap lower bound of (cascade − always-Opus) accuracy > −2.0 pp.
- **Cost per item:** answer cost **plus check overhead** (every check call is priced from its real token usage), with
  dev/tuning cost reported separately and amortised.
- **Latency:** end-to-end per item = Σ answer latencies + Σ check latencies along the item's path, p50/p95. Also
  reported:
  - latency of non-escalated items
  - latency of escalated items (the **sequential escalation penalty**)
  - the check's own p50
- **Escalation rate per tier:** e1 = P(Haiku → Sonnet), e2 = P(Sonnet → Opus | escalated), final-tier split.
- **Where it escalates:** the reason breakdown (structural fail vs check below τ); for code, the step index (§3.2).
- **Check quality on held-out**, which can be scored because ground truth exists:
  - false-escalation rate (escalated a correct answer)
  - missed-error rate (released a wrong answer)
  - AUROC of check confidence vs correctness

### 2.3 Audit log (every escalation and every release)

Stored in `demo/data/cascade/<set>/audit.jsonl`, one line per tier decision:

| field | type | meaning |
|---|---|---|
| `item_id`, `set`, `subset` | str | dataset ids |
| `step` | int | 0 for single-shot; agent step index for multi-step |
| `tier_from`, `tier_to` | str | `to` = `release` when no escalation |
| `structural` | obj | `{parsed, letter, truncated, stop}` or `{tests_run, tests_passed}` |
| `signal` | obj | `{check_model, verdict, confidence, reason}` |
| `threshold` | float | τ used (from the frozen file) |
| `reason` | enum | `structural_fail` / `below_threshold` / `released` / `last_tier` |
| `answer_tokens_in/out`, `answer_usd`, `answer_latency_ms` | num | the call being judged |
| `check_tokens_in/out`, `check_usd`, `check_latency_ms` | num | the check call |
| `cascade_config_sha256` | str | the frozen hash |
| `t` | ISO-8601 with offset | wall clock |

The per-arm `cascade.json` keeps the final answer per item in the same record shape as `sonnet.json`/`opus.json` (plus
`final_tier`, `path`), so `analyse` can reuse the existing code.

### 2.4 Latency penalty from the existing records

These are ESTIMATES. Measured ARC p50 (dev + held-out pooled):

- Sonnet: 1516 ms
- Opus: 2142 ms

Haiku and the check are unmeasured:

- Haiku is estimated at 1315 ms, from Sonnet's ARC p50 × 0.868 (the Haiku/Sonnet p50 ratio on the dev-matrix
  `reasoning` slice).
- The check's latency is **unmeasured**; the Haiku estimate stands in for it.

Per-item latency by path:

| Path | Calls | Latency |
|---|---|---|
| Released at Haiku | Haiku + check | ≈ 2.6 s |
| Escalated to Sonnet | Haiku + check, Sonnet + check | ≈ 5.5 s |
| Escalated to Opus | all of the above + Opus | ≈ 7.6 s |

For comparison, always-Sonnet's measured held-out p50 is 1.5 s.

So on single-shot data the cascade is **slower** than always-Sonnet even with zero escalation, because the check is
sequential. Expected p50 under the scenarios in §4: 2.8 / 3.3 / 4.2 s. This is the honest price of "verify before
release"; Kiro avoids it only because a multi-step session keeps working while the check runs.

## 3. Fit per dataset

### 3.1 Single-shot: answer → verify → escalate

| Dataset | Structural check | Independent check | Fit |
|---|---|---|---|
| **ARC** (MCQ) | `Final answer: <A–E>` parse, in-options, not truncated | judge verdict + confidence on the chosen letter | Mechanically clean, but **at ceiling**: held-out Sonnet 300/300 (Wilson 98.7–100%), Opus 299/300 (98.1–99.9%) (`data/arc/heldout_arc/*.json`). Accuracy cannot improve; the run can only show **cost** (and the latency penalty). Haiku would have to be near-ceiling too for any saving (see §4). |
| **SQuAD 2.0** (span or "unanswerable") | non-empty; abstention phrase vs span; span appears verbatim in the passage (cheap, generic: "quoted exactly where possible" is already in the generic prompt) | judge checks support in the passage and answerability | **Good fit.** The unanswerable half is where small models fail (hallucinated spans); the verbatim-span check catches part of it for free. |
| **IFEval** (verifiable instructions) | length, not truncated | judge checks each stated instruction | **Fit with a leakage caveat.** IFEval's own instruction checkers *are* the scorer, so using them as the runtime verifier makes the cascade grade itself with the answer key. Default: do **not** use the IFEval checker at runtime; use only the generic judge plus format checks. A "checker-as-verifier" variant may be reported separately, labelled as an upper bound. |

### 3.2 Multi-step: per-step checks with a progress-summary handoff (BigCodeBench)

This is Kiro's natural setting:

- Haiku runs an agent loop: write solution → run → read errors → revise, up to N steps (N frozen, e.g. 4).
- After every step, a $0 structural check runs:
  - the code parses
  - it imports only allowed libs
  - it executes
  - the model's own unit tests and the docstring examples pass
- The independent check runs on the trajectory **asynchronously**, so the loop does not wait on it. It looks for signs
  that progress has stopped:
  - the same error repeated over 2 steps
  - a diff that reverts earlier work
  - no new test passing over 2 steps
  - a check verdict below τ
- **Handoff** fills `progress_summary` with:
  - task statement
  - current best code (or its sha256 plus the code itself)
  - the test results table
  - failing errors (last 2)
  - what has been tried (one line per step)
  - the check's reason

  Sonnet then continues from that state instead of restarting. The audit log records the `step` at which it escalated,
  so we can show "where it gets hard" the way Kiro does.
- **Leakage rule:** BigCodeBench's hidden test suite is the **scorer** and is never run during the cascade. Only
  model-written tests and examples that are visible in the prompt count as the verifier.

### 3.3 Verdict

| Dataset | Verdict |
|---|---|
| ARC | **Weak**: cost-only story, at ceiling, and the check's overhead competes with the small Haiku/Sonnet price gap |
| SQuAD 2.0 | **Good** |
| IFEval | **Moderate**: good fit, but with the scorer-as-verifier leakage rule |
| BigCodeBench | **Best fit** (true multi-step, tests as verifier, real handoff) |

## 4. ARC cost projection (ESTIMATE, $0) and plan

### 4.1 Inputs

- **Measured** ARC records:
  - held-out per answer: Sonnet **$0.001746**, Opus **$0.004176**
  - mean tokens in/out: Sonnet 276.9 / 119.3, Opus 276.9 / 134.4
  - dev: Sonnet 39/40, Opus 40/40
- **Haiku 4.5 on ARC: no measured data. ESTIMATED** as Sonnet's ARC tokens × the Haiku/Sonnet ratios on the plan D
  dev matrix `reasoning` slice (same 80 items, same generic prompt; `data/generic/haiku-4.5.off.dev.json` vs
  `sonnet-5.5.medium.dev.json`):
  - input × 0.748 (a different tokenizer)
  - output × 1.401
  - On that slice Haiku passed 77/80 and Sonnet 79/80.
- **Check (DeepSeek V3.2):**
  - input = the ARC prompt + the answer + **100 preamble tokens (ASSUMPTION)**
  - output = **66 tokens** (`cross_family_check.est_output_tokens`, itself an assumption in `config.json`)
  - worst case = its 1200 cap
- **Escalation rates are ASSUMED scenarios:**

  | Scenario | e1 (H→S) | e2 (S→O \| escalated) | Tokens |
  |---|---|---|---|
  | low | 5% | 0% | p25 |
  | expected | 19.52% (Kiro's DeepSWE handoff share, a different benchmark) | 25% | mean |
  | high | 40% | 50% | p95 |

- **Dev:**
  - New calls: 40 Haiku answers + 40 checks on Haiku + 40 checks on the existing dev Sonnet answers.
  - Dev Sonnet/Opus answers are reused (dev only).
  - Plus 10 discarded Haiku warmups.

### 4.2 Projection

From `python3 demo/cascade_estimate.py` → `demo/data/estimate.cascade_arc.json`:

| Scenario | dev | warmup | held-out | **total** | check share of held-out cost |
|---|---|---|---|---|---|
| low | $0.065 | $0.008 | $0.396 | **$0.47** | 33% |
| expected | $0.077 | $0.010 | $0.638 | **$0.73** | 26% |
| high | $0.106 | $0.016 | $1.412 | **$1.53** | 16% |
| worst case (every call at its cap, every item escalates to Opus) | | | | $72.21 (reported only) | |

All are well under the ~$50 stop flag and the $500 cap. The ledger stood at $228.33 at local commit `a591c84` on
`feat/arc-dataset`, after the stopped routed pass; that commit is not in this branch.

### 4.3 What the projection says, before any run

Per-item cost on held-out at mean tokens, for each value of e1 (e2 = 25%), compared with the measured baselines:

| e1 | cascade $/item | vs always-Sonnet | vs always-Opus |
|---|---|---|---|
| 0% | 0.00150 | 0.86× | 0.36× |
| 5% | 0.00166 | 0.95× | 0.40× |
| 19.52% | 0.00213 | 1.22× | 0.51× |
| 40% | 0.00279 | 1.60× | 0.67× |

- **Break-even vs always-Sonnet is e1 ≈ 7.7%** (with the DeepSeek check). With the GPT-6 Luna check, at e1 = 19.52%
  the cascade costs $0.00176/item, roughly break-even with always-Sonnet.
- The cascade beats always-Opus on cost in every scenario, but on ARC always-Sonnet is already 300/300. So the honest
  baseline to beat is Sonnet, and with Haiku 4.5's price ($1/$5) only half of Sonnet's ($2/$10), the check's overhead
  eats most of the gap.
- **Alternative two-tier cascade, Sonnet → Opus** (same check; ESTIMATE):
  - $0.00217/item at e = 0%, $0.00299 at 19.52%
  - That is 0.52–0.72× always-Opus, but still dearer than always-Sonnet, and on ARC Opus does not beat Sonnet.
- **Structural-only Haiku → Sonnet** (free check):
  - $0.00104–0.00138/item (0.60–0.79× always-Sonnet), but with no independent check it is not Kiro's design. It is a
    lower bound on cost, and its accuracy is unknown.
- Haiku 5.5 would change this a lot. Its list price is 1/10 of Haiku 4.5's, but it is `needs_access` and has no
  measured tokens, so no figure is given.
- **Talk-worthy finding:** a cascade pays only when (a) the price gap between tiers is large relative to the check, and
  (b) the small tier is usually right. ARC tests (b) cheaply; SQuAD/BigCodeBench test whether quality is retained.

### 4.4 Branch / PR plan

- Branch `explore/eval-driven-cascade`, cut from `origin/feat/arc-dataset` at `5f3862a`, as a **draft PR with base
  `feat/arc-dataset`**. Never `main`, no force-push, no merge by agents.
- This PR contains only this doc and the $0 `demo/cascade_estimate.py` with its outputs.
- Implementation would come in a follow-up commit on the same branch, still draft, and only after Luca says go.

### 4.5 Implementation steps (after Luca's ok, all $0 until step 5)

1. `demo/cascade.py`:
   - `structural_check` (per answer format: letter / span / free text / code)
   - `check_prompt` (one generic prompt, sha256 frozen)
   - `run_item` (control flow §1.2, payload §1.5, audit §2.3)
   - modes: `verify`, `estimate`, `dry-run` (zero Bedrock calls; fake answers exercise every path), `collect --tier`,
     `tune`, `freeze`, `analyse`
2. Reuse `models.ask` and `models.check_budget()`, the ledger tag `cascade.<set>.<tier|check>`, `--cap-usd`, and the
   held-out guard from `arc_run.py`.
3. `config.json` gains a `cascade` block (status PROPOSED), and no existing key changes. The frozen router file is
   untouched.
4. `tune`: offline grid over dev records → `cascade.frozen.json` + hash.
5. Paid (each step needs Luca's word and cap):
   - dev Haiku + checks (~$0.07–0.11 ESTIMATE)
   - then a short preflight that measures check latency and real output tokens; update this projection
   - then held-out once
6. `analyse` → `demo/data/cascade/heldout_arc.result.json`, then a report to TalksBot.

### 4.6 Test plan

- **Unit tests** (`demo/tests/test_cascade.py`):
  - structural parser on letter, numeric and 1–5 keys
  - truncation (`stop == max_tokens`) forces escalation
  - τ comparison edges (= τ releases)
  - FAIL verdict → confidence 0
  - Opus is never checked
  - at most 3 answers and 2 checks per item
  - single-shot handoff payload is never injected into the prompt
- **Guards:**
  - `cascade_config_sha256` mismatch → refuse
  - held-out without the guard → refuse
  - budget-ledger stop honoured (with `DEMO_SPEND_LEDGER` pointed at a temp file)
- **Dry-run** asserts **zero** Bedrock clients are constructed (same pattern as `test_arc.py`).
- **Audit-log schema test:** every escalation line has all fields in §2.3, and costs sum to the arm total.
- **Leakage tests:** the held-out ids never appear in tuning inputs; BigCodeBench hidden tests are never imported by
  the cascade runner.
- **Regression:** the existing suite still passes. On this branch at `5f3862a` + this doc, the result is 143 passed,
  3 skipped and 2 failed. Both failures predate this change: `test_rebuild_is_deterministic` needs `pyarrow`, which
  the box environment lacks, and `test_estimate_stays_under_flag_and_matches_ledger` pins the ledger at $226.03 from
  before the ARC paid collects. Neither is touched here.
