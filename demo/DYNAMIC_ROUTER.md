# Dynamic router (cost vs quality, minimum-quality floor) — design + harness

Status: implemented and unit-tested with a mocked judge / simulated backend. **No real results yet**: every
number produced by `--backend mock` is a simulation (the figures are stamped "SIMULATED"; mock outputs are
gitignored). Parameters are untuned defaults until `simulate.py tune --backend replay` is run on DEV.

## Mechanism (`dynamic_router.py`)
1. Router features per request: the local Strands Decider answers a 4-type question (`router.CRITERIA_DYNAMIC`:
   faq / extraction / reasoning / out_of_scope) → predicted type *k* + confidence. Never the dataset label.
2. Route to `cheap_tier[k]` if confidence ≥ T_k, else `strong_tier` (Sonnet 4.5). Unknown type → strong.
3. Exploration: with probability `explore_rate` (5%) the request goes to the *other* tier (cheap↔strong), so
   low-confidence traffic is still sampled on the cheap tier and recovery can be detected.
4. Label-free judge on a sample: `judge_rate` (10%) of responses, plus every explored one (`judge_explored`).
   The judge sees request + answer + predicted type (`models.LABEL_FREE_RUBRIC`, no reference block).
5. Controller per type: cheap-tier verdicts go to a sliding window (`window`). Once it holds `min_samples` and
   `cooldown` new verdicts since the last move: q < floor → T_k += step (more Sonnet); q > floor + margin →
   T_k −= step. Clamp [t_min, t_max] = [0.30, 0.70]. Strong-tier verdicts never move T_k.
6. Latency/throttling fallback: config stub only (`latency_fallback.enabled`); enabling it raises NotImplementedError.

Label leakage is blocked in code: `decide(type: str, confidence: float)` and `feedback(type, tier, verdict: bool)`
type-check their inputs (passing an item/dict raises), the module imports no dataset code, and
`test_poisoned_labels_do_not_change_routing` shows poisoning slice/expected/rubric/domain/cluster gives the
identical tier + T_k trajectory. Labels are read only by the harness's final scoring.

## Config (`config.json` → `dynamic_router`)
| key | default | meaning |
|---|---|---|
| types | faq, extraction, reasoning, out_of_scope | predicted types with their own T_k |
| cheap_tier | faq→small, extraction→medium, reasoning→medium, out_of_scope→small | **[DECIDE]** tier used when conf ≥ T_k |
| strong_tier | large | Sonnet 4.5 |
| t_init / t_min / t_max | 0.45 each / 0.30 / 0.70 | start + clamp |
| step | 0.02 | one move |
| floor / margin | 0.90 / 0.03 | raise below floor, lower above floor+margin (dead band between) |
| window / min_samples / cooldown | 30 / 15 / 5 | judged cheap-tier verdicts per type |
| judge_rate / judge_explored | 0.10 / true | learning-signal sampling |
| explore_rate | 0.05 | fixed exploration |
| feedback_delay | 0 | verdict arrives N requests later (judge latency) |
| seed | 20261202 | one RNG for exploration + judge sampling; order stream seeded separately |
| latency_fallback | enabled false, p95_budget_ms 8000 | stub |

`simulate.py tune --backend replay` (DEV only; refuses held-out) grid-searches step × window × margin × t_init and
writes `data/dynamic_params.dev_calib_v1.json`, which held-out runs load automatically (`--no-tuned` to ignore).

## Harness (`simulate.py`)
- Same fixed, seeded order for all 4 strategies: always Nova Micro, always Sonnet 4.5, static router
  (demo.route rule, T from `data/threshold.dev_calib_v1.json` if present, else config 0.45; `--static-t`),
  dynamic router. Each decision is made before that request's verdict exists; `feedback_delay` delays it further.
- Scenarios: `stream` (whole set), `shift` (Banking77 225 → GSM8K burst 150 → Banking77 225 on held-out).
- Backends: `mock` (simulation, tests); `replay` (answers, costs, reference verdicts from `benchmark.<set>.json`;
  label-free verdicts cached in `data/judge_free.<set>.json`, fetched only with `--allow-calls`).
- Output: `data/sim/<scenario>.<set>.<backend>.csv` (per strategy × step: tier, explored, judged, pass, cost,
  latency, cum_cost, cum_quality, T_k) + `.summary.json`; `plot_curves.py <stem>` → png/svg.

## Known limits (worth saying on stage)
- Reaction time is bounded by the judge sample: at 10% judging and min_samples 15, a type needs ~150 requests of
  cheap-tier traffic before its first move; a 150-request GSM8K burst barely moves T_reasoning. Tune on DEV, or
  raise judge_rate for low-volume types.
- T_k ≤ 0.70 means a cheap tier that is below the floor for *every* confidence cannot be fully switched off;
  the floor is then only approached. That is a deliberate guard-rail, not a guarantee.
- Final quality is the reference-based verdict; the learning signal is a different, label-free judge, so the
  controller's notion of "quality" can drift from the scored one (measure their agreement on DEV).

## Commands
```bash
cd demo
uv run --group dev pytest -q tests                               # unit tests, no calls
uv run python simulate.py --backend mock --scenario shift        # dry run (SIMULATED)
uv run python simulate.py --estimate --set heldout               # call counts
uv run python simulate.py decide --set dev && uv run python simulate.py decide --set heldout   # Decider (Mac)
uv run python benchmark.py --set dev && uv run python simulate.py tune --backend replay --allow-calls
uv run python benchmark.py --set heldout
uv run python simulate.py --backend replay --scenario stream --set heldout --allow-calls
uv run python simulate.py --backend replay --scenario shift  --set heldout --allow-calls
uv run --group plot python plot_curves.py stream.heldout.replay
uv run --group plot python plot_curves.py shift.heldout.replay
```
