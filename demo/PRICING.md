# Pricing used for cost numbers (Amazon Bedrock, on-demand, us-east-1)

Retrieved **2026-10-31** (Europe/Rome). USD per 1M tokens, standard (non-batch, non-cached) on-demand, short context.
Every price lives in `config.json` with a `price_source` / `_price_note`; this file is the human-readable copy.
Model choice (Opus 5.5 strong, Nova Micro cheap for every type) is **Luca's decision of 2026-10-31 15:21**.

| role | config key | Bedrock model ID | input | output | pricing row used | source |
|---|---|---|---|---|---|---|
| cheap tier (all types) | `models.small` | `us.amazon.nova-micro-v1:0` | 0.035 | 0.14 | US (cross-Region `us.` profile) | [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) → Amazon Nova |
| strong tier | `models.large` | `us.anthropic.claude-opus-5-5` | 4.40 | 22.00 | Geo / In-region (`us.` profile) | [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) → Anthropic; [model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-opus-5-5.html) defers to the pricing page |
| final-vote judge (reference-based) | `judge` | `global.openai.gpt-5.6-sol` | 4.00 | 20.00 | **Global** cross-Region inference | [model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-openai-gpt-56-sol.html) (linked from the pricing page) |
| learning judge (router signal, label-free) — **proposed, pending Luca** | `learning_judge` | `mistral.ministral-3-14b-instruct` | 0.20 | 0.20 | on-demand Standard, in-region | AWS Price List API, service `AmazonBedrock`, us-east-1, usage types `USE1-Ministral-3-14b-Instruct-input-tokens` / `-output-tokens` ($0.0002 per 1K each); same rows as the [pricing page](https://aws.amazon.com/bedrock/pricing/) → Mistral AI |

Notes
- How the numbers were read: the pricing page renders prices client-side from AWS's public price files
  (`b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/{bedrockfoundationmodels,bedrock}/USD/current/*.json`, region
  "US East (N. Virginia)"); the page's own section headings tell the Global and Geo/In-region tables apart.
- Opus 5.5 via the **global.** profile would be $4.00 / $20.00. We use `us.` (Luca's ID), so $4.40 / $22.00.
- Judge: the Geo/In-region rate is $4.40 / $22.00; we call the **global.** ID, so $4.00 / $20.00.
  **This is a promotional rate**: AWS What's New, 2026-08-21
  ([link](https://aws.amazon.com/about-aws/whats-new/2026/08/bedrock-openai-gpt-56-sol-reduced-pricing/)), says it is
  "available at least through November 21, 2026". `config.json judge.price_valid_at_least_until = 2026-11-21`;
  `models.judge_price()` prints a warning after that date. Re-check the price before any run after 21 Nov.
- Nova Micro was already in config at this price. It was re-verified against the same price file, unchanged.
- `models.medium` (Claude Haiku 4.5) is legacy: it is used only by the live50 stage demo, and its price was not re-verified.

## Guards (no invented numbers)
- `models.model_price(tier)` / `models.judge_price()` raise `SystemExit("... refused ...")` when `in`/`out` is `null`.
  They are called by `ask()`, `judge()`, `benchmark.py` (`require_prices` at start-up, so before any call) and every
  estimator. A placeholder price therefore blocks paid runs *and* cost estimates. Tested in `tests/test_dynamic_router.py`.
- AWS profile: `config.json aws_profile = "hero-main"` (Luca, 2026-10-31; account 012889498144, us-east-1).
  `DEMO_AWS_PROFILE` overrides it. `preflight.sh` fails if `sts get-caller-identity` is not account 012889498144.

## Assumptions behind estimates (not measured; replace after the first paid run)
- Judge output ≈ 400 tokens per verdict (`judge.est_output_tokens`), cap 1,200 (`judge.max_output_tokens`). The judge
  cost per call is dominated by output: ~$0.008 output + ~$0.002 input ≈ **$0.01 per verdict**.
- Opus 5.5 has adaptive thinking always on. Thinking tokens bill as output, so estimates add
  `est_output_tokens_extra = 300` per answer. `temperature: null` (omitted) and `max_tokens: 2000` are an **engineering
  proposal, not verified and not a Luca decision**. Check them with one call in preflight before the run.
- Worst cases (every answer at its `max_tokens` cap) are printed by `benchmark.py --estimate`.

## Real-run estimate (new design, 2026-10-31 17:30 Rome; `uv run python estimate_plan.py`, no calls)
Design (DECISIONS.md 18–20): the learning judge (Ministral 3 14B) is the router's signal; GPT-5.6 Sol gives the final
vote on every benchmark answer, and the per-type agreement check reuses those verdicts (no extra Sol calls). The
learning judge scores every dev and held-out answer once, which costs cents. That cache feeds the agreement gate,
tuning, the 5% random sample, filter on/off and the stress test. All sequential runs replay the caches: 0 new calls.

| step | calls | typical $ | worst $ |
|---|---|---|---|
| 0 smoke: 1 Opus 5.5 call + 1 learning-judge call | 2 | 0.01 | 0.05 |
| 1 GPT-5.6 Sol vs CUAD annotations (`judge_agreement.py`, 50 items × 2) | 100 | 1.29 | 2.89 |
| 2 dev benchmark: 720 answers (Nova Micro + Opus 5.5) + 720 Sol final votes | 1,440 | 11.25 | 35.20 |
| 3 learning judge on all 720 dev answers | 720 | 0.07 | 0.24 |
| 4 held-out benchmark: 2,700 answers + 2,700 Sol final votes | 5,400 | 42.26 | 132.07 |
| 5 learning judge on all 2,700 held-out answers | 2,700 | 0.26 | 0.89 |
| 6 sequential runs (stream / shift / stress × dev / held-out, filter on/off, tuning, static T) | 0 | 0.00 | 0.00 |
| **total** | 10,362 | **55.14** | 171.33 |

Typical total $55.14 is within Luca's ~$65 stop, so the run proceeds. The worst case assumes every output hits its cap.
Two guards stop the run before it can cross the budget:
- `models.check_budget()` refuses any paid call once `data/spend_ledger.jsonl` (the real cost of every call, from
  token usage) plus the next step would exceed $65.
- After the dev benchmark, the held-out estimate is recomputed from the measured dev token counts and is
  started only if spent + projected ≤ $65.

### Actual spend (2026-10-31, `data/spend_ledger.jsonl`)
| step | estimate $ | actual $ |
|---|---|---|
| smoke | 0.01 | 0.002 |
| Sol vs CUAD | 1.29 | 0.36 |
| dev benchmark | 11.25 | 5.61 |
| learning judge dev | 0.07 | 0.06 |
| held-out benchmark | 42.26 | 20.96 (re-estimated from dev tokens before the start: 22.14) |
| learning judge held-out | 0.26 | 0.22 |
| replays | 0 | 0 |
| **total** | **55.14** | **27.23** |

Measured per verdict on held-out: GPT-5.6 Sol $0.00265, Ministral 3 14B $0.000083 (~1/32).

### Prepared, not run: prompt-fix v2 dev pass (`prompt_fix.py estimate`, 2026-10-31 22:40)
Cross-family check judge (proposed): **DeepSeek V3.2** `deepseek.v3.2`, $0.62 in / $1.85 out per 1M tokens. Source:
AWS Price List API, AmazonBedrock us-east-1, usage types `USE1-deepseek.v3.2-input-tokens` / `-output-tokens`
($0.00062 / $0.00185 per 1K), retrieved 2026-10-31. Its output tokens are not measured: the estimate assumes 66 (Sol's
measured mean on the same answers), with 1,200 as the worst case.

| step | calls | typical $ | worst $ |
|---|---|---|---|
| candidates (Nova Micro + Opus 5.5, prompt v2) | 406 | 2.17 | 9.05 |
| GPT-5.6 Sol final vote | 406 | 3.88 | 10.37 |
| Ministral 3 14B learning judge | 406 | 0.04 | 0.12 |
| DeepSeek V3.2 cross-family sample | 100 | 0.03 | 0.32 |
| **total** | | **6.11** | **19.86** |

Typical takes the larger of two figures: the formula estimate, and what the same 406 answers cost with today's prompts
($1.55 candidates, $0.97 Sol, $0.02 learning judge). The Sol formula assumes 400 output tokens, but the dev run measured
66, so the typical total is conservative (about $2.56 on recorded costs). If the pass is run, spend goes from $27.23 to
about $33.3 typical, or $47.1 worst case, both under the $65 budget.
