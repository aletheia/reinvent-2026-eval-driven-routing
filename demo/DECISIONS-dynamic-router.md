# Branch notes for DECISIONS.md (feat/dynamic-router)

Main's `DECISIONS.md` is not edited from this branch. These are the entries and open items to carry over when Luca
merges or updates the log. Times are Europe/Rome.

## Taken (Luca, 2026-10-31 15:21)
| proposed # | decision | decided by |
|---|---|---|
| 15 | Model tiers for the held-out evaluation and the dynamic router: **Claude Opus 5.5** (`us.anthropic.claude-opus-5-5`) is the strong tier (replaces Sonnet 4.5); **Amazon Nova Micro** (`us.amazon.nova-micro-v1:0`) is the cheap tier for **all** request types (no Haiku). Judge stays GPT-5.6 sol (`global.openai.gpt-5.6-sol`). Baselines: "always small" = always Nova Micro, "always big" = always Opus 5.5. | Luca |
| 16 | Real runs use AWS profile `hero-main` (account 012889498144, us-east-1). It is the configurable default (`config.json aws_profile`, override `DEMO_AWS_PROFILE`). | Luca |

## Implemented as requested by the Engineering Lead review (2026-10-31)
- Prices come from the official Bedrock pricing pages with source + retrieval date (`PRICING.md`). A null price blocks runs.
- Every strategy's cost includes its judge calls. The dynamic router pays its run-time label-free judge calls (sampled +
  explored) in its cumulative curve. The static and dynamic routers carry their one-off dev setup cost, shown both as a
  fixed offset and amortised. Plots show candidate, judge and total cost on separate panels.
- `simulate.py tune` (dev only): minimise total cost (candidate + judge) subject to judged quality ≥ floor, and report
  time-to-first-threshold-move and burst reaction. The grid includes judge_rate 0.1/0.2/0.3 and smaller window/min_samples.

## Open (need Luca)
1. **Floor vs clamp**: in the mock simulation no tuning config reaches the 90% floor with Nova Micro as the only cheap
   tier, because the T_k ≤ 0.70 clamp keeps most confident traffic on Nova even when Nova is below the floor. If real dev data show the same, the options are raising t_max,
   per-type t_max (e.g. reasoning), or stating on stage that the floor is approached, not guaranteed. *(Mock only, not a result.)*
2. Opus 5.5 inference settings (`temperature` omitted, `max_tokens` 2000, +300 thinking tokens in estimates): engineering
   proposal, unverified. Needs one preflight call.
3. Stage demo (live50) recordings and RUNBOOK lines are from Sonnet/Haiku. config `models.large` is now Opus, so a live
   stage run would call Opus. Should the stage demo switch, or keep Sonnet as a separate tier? Slide numbers unchanged.
4. Judge price is promotional "at least through 2026-11-21". Re-check before any run after that date.
5. Still pending from phase 1 (values kept, marked "proposed, pending Luca"): Banking77 FAQ prompt wording, CUAD max_tokens.
6. `check_prices.py` may not list an Opus 5.5 SKU in the Price List API yet. Verify the prices manually with `PRICING.md`.
