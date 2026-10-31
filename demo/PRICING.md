# Pricing used for cost numbers (Amazon Bedrock, on-demand, us-east-1)

Retrieved **2026-10-31** (Europe/Rome). USD per 1M tokens, standard (non-batch, non-cached) on-demand, short context.
Every price lives in `config.json` with a `price_source` / `_price_note`; this file is the human-readable copy.
Model choice (Opus 5.5 strong, Nova Micro cheap for every type) is **Luca's decision of 2026-10-31 15:21**.

| role | config key | Bedrock model ID | input | output | pricing row used | source |
|---|---|---|---|---|---|---|
| cheap tier (all types) | `models.small` | `us.amazon.nova-micro-v1:0` | 0.035 | 0.14 | US (cross-Region `us.` profile) | [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) → Amazon Nova |
| strong tier | `models.large` | `us.anthropic.claude-opus-5-5` | 4.40 | 22.00 | Geo / In-region (`us.` profile) | [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) → Anthropic; [model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-opus-5-5.html) defers to the pricing page |
| judge (reference + label-free) | `judge` | `global.openai.gpt-5.6-sol` | 4.00 | 20.00 | **Global** cross-Region inference | [model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-openai-gpt-56-sol.html) (linked from the pricing page) |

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
