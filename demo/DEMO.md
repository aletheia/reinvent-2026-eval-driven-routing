# COM322 stage demo (CLI)

A projector-friendly terminal demo of eval-driven routing.

## Web UI (router v3: recorded $0, or live Bedrock)

A browser version of the same replay, with the reasoning written next to each step. Recorded mode is read-only and calls no model. Live mode calls Amazon Bedrock and costs real money.

```bash
./demo/launch-web.sh              # opens http://127.0.0.1:8780
./demo/launch-web.sh --port 9000 --no-open
```

It needs `uv` or Python 3.10+. The launcher installs `boto3` and `httpx` into a throwaway environment for Live mode; nothing is added to the project. The server binds to `127.0.0.1`. At startup it recomputes every dial position from the per-request records and checks each row against `data/<ds>/heldout_<ds>.result.v3.json`; if one disagrees, it refuses to start.

**Data source switch (top of the page).**

- **Recorded · $0** (default). Every number and answer is read from committed files. No network, no AWS account. Only `GET` requests are served.
- **Live Bedrock · paid.** Calls Amazon Bedrock with the same model, request shape and system prompt as the recorded runs. Nothing is called until you arm it: you set a session cap in USD (maximum 25), check the AWS login (a free STS call that shows only the last four digits of the account), tick the confirmation box and press Arm. Each call is refused before it is sent if its worst-case cost would push the session past the cap or the repo's budget in `config.json`; real cost comes from the response's token usage and is appended to `data/spend_ledger.jsonl`. Autoplay and "Preview routing" never call a model. Switching back to Recorded disarms.
- Live results are single fresh samples. The text can differ from the recording, so the page shows recorded and live side by side (correct, cost, latency, tokens). Live answers to held-out items are scored locally but are **not** written to any result file; only the ledger changes.
- **Route your own request** (section 6): paste text, pick the closest dataset router, let the local Decider classify it (needs `demo/decider.sh` running; otherwise choose the category by hand), preview the routing for free, then run live. Custom requests have no reference answer, so they are not scored.

Live mode runs on any machine with Bedrock access. Type your AWS profile name in the live panel (the page suggests the profiles found in your AWS config); leave it empty to use boto3's default credential chain (`AWS_PROFILE`, `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`, SSO default, instance or container role). Without input, the profile is `DEMO_AWS_PROFILE`, then `config.json aws_profile` if it exists locally, else the default chain. `DEMO_AWS_REGION` overrides the region in `config.json` (the three models need access there). `DEMO_AWS_ACCOUNT_ID`, if set, must match the signed-in account. The same rules apply to `setup.sh`, `preflight.sh` and every script that calls Bedrock. The POST endpoints are protected by a per-process token embedded in the page, a Host and Origin check, a JSON content type and a body-size limit, so another website open in your browser cannot trigger a paid call.

The page has seven parts:

1. **The idea.** Plain definitions of held-out, frozen router, category, λ, and gold versus judge.
2. **The three models.** Always-Luna, always-Sonnet and always-Opus over all 2,697 requests.
3. **The dial.** Five frozen operating points (L50 to L86), gold or judge-tuned. Shows accuracy and cost against Opus and Sonnet, the routing mix, and an accuracy-versus-cost chart.
4. **Per dataset.** The same dial for each of the nine datasets, with Wilson 95% intervals. Click a row to replay it.
5. **Watch it route.** One request at a time: its category, the rule's score for each model, the recorded answer from the chosen model, and what Opus did. Filters jump to the requests where routing saved money, or lost a point. When all requests of a dataset have been shown, the page checks its totals against the table.
6. **Route your own request.** Free routing preview and, in Live mode, a paid run.
7. **Read with care.** The limits of the evidence.

Rule scores shown in step 2 are the rule itself: accuracy points gained over Luna on dev, minus extra cost converted at λ. The tests check that the highest score is the model the policy chose for all 440 category and dial combinations.

## Default: router v3 ($0)

`cli.py run` with no `--config` replays **router v3** (the λ dial in `ds_v3.py` and `data/frozen_router.<ds>.router_v3.json`). The default operating points are gold **L50** and **L80**. It reads cached held-out Luna, Sonnet, and Opus answers and the frozen policies. It does not call Bedrock.

```bash
cd demo
uv run python cli.py run                         # router v3, gold L50 and L80
uv run python cli.py run --router v2             # frozen router v2 tier map, still selectable
uv run python cli.py run --point L50             # one v3 point
uv run python cli.py run --source judge --point L80
```

Each row is checked against `data/<ds>/heldout_<ds>.result.v3.json` (or the v2 result file when `--router v2`). The printout is one row per dataset and operating point: accuracy, always-Opus accuracy, cost saved versus always-Opus, and the routing split (Luna / Sonnet / Opus).

## Earlier per-type configs

Built with `rich`, 120 columns wide. **Replay mode costs $0.** It reads only DEV data:
- the dev set;
- the router's cached predictions (`data/router_decisions.dynamic.dev.json`, from the local Decider classifier);
- the cached dev answers of each model cell;
- the cached Sol and Opus 5.5 verdicts.

Held-out files are never opened.

## Before the talk (once)

```bash
cd demo
uv sync
uv run python cli.py list                 # the configs
uv run python -m pytest -q tests/test_cli.py
```

## On stage

```bash
cd demo
# Default: router v3 λ dial, gold L50 and L80, every held-out item, $0
uv run python cli.py run

# Router v2 on the same cached answers, if you want the previous tier map
uv run python cli.py run --router v2

# Earlier per-type stage configs (still replay, still $0)
# 1. The new routing (Nova removed, out-of-scope -> GPT-6 Luna): 12 requests, paced at 1.5 s each
uv run python cli.py run --config no-nova --speed 1.5

# 2. The old frozen per-type@0.92 with Nova Micro, same requests (same seed) for a side-by-side
uv run python cli.py run --config old-nova --speed 1.5

# 2b. The headline route (frontier recommended under the Opus judge): routed Sonnet 5.5 medium @0.98.
#     faq, reasoning, out_of_scope -> Sonnet 5.5 medium; extraction -> Sonnet 5.5 medium if the Decider
#     confidence >= 0.90, else Opus 5.5 medium (static:0.9). 0.98 is the per-type quality target (>= 98% of
#     always-Opus on dev), not a confidence threshold. Adds a panel quoting data/generic/frontier.dev.opus_only.json.
uv run python cli.py run --config headline --rule opus --speed 1.5

# 3. The reference: always Opus 5.5 medium
uv run python cli.py run --config always-opus --speed 1.0

# Whole dev set, no pacing (the summary then equals no_nova.py's numbers)
uv run python cli.py run --config no-nova --limit 360 --speed 0
```

From the repo root, the same commands work as `uv run --project demo python -m demo.cli run --config no-nova`.

## What `--config` shows

**Per-request feed.** Each request shows:
- its dataset type;
- the router-predicted type and the router's confidence, with MISROUTED flagged in yellow;
- the chosen model;
- the request and a snippet of the answer;
- the Sol and Opus verdicts (PASS / FAIL), plus both one-line reasons when the two judges disagree;
- cost and latency.

**Progress bar.** It shows the running pass count and spend. With `--speed`, it also names the phase: routing, answering, judging.

**Result panel.** The config against always-Opus on the same requests:
- quality under the four verdict rules (Sol only, Opus only, Sol AND Opus, Sol OR Opus), each with a 95% CI;
- the delta in pp, with a paired-bootstrap CI;
- cost per 360 requests and % savings;
- p50/p95 latency of those requests.

**Full-dev reference table.** All 360 dev requests, with latency from the clean pass, taken from `data/generic/no_nova.dev.json`.

**Headline figures** (only `--config headline`). The full-dev point quoted from `data/generic/frontier.dev.opus_only.json`, not recomputed: out-of-fold quality delta vs always-Opus with its 95% CI, cost, and p50/p95 from the clean latency pass. With `--limit 360` the replay's own Opus-only quality and cost equal that file (and its Sol-only quality equals `frontier.dev.json`); its latency differs because the replay uses each answer's recorded latency, not the clean pass.

**Chart.** Cost vs quality bars per config. The quality axis runs from 50% to 85% and is labelled on screen.

## Flags

**Run options**

| Flag | Effect |
|---|---|
| `--router` | `v3` (default when omitted) or `v2`. Not combined with `--config`. |
| `--point` | v3 operating points, comma-separated. Default `L50,L80`. Also `L60`, `L70`, `L86`. |
| `--source` | v3 quality source: `gold` (default) or `judge`. |
| `--config NAME` | Earlier per-type demo. One of: `old-nova`, `no-nova`, `luna-ext-sonnet`, `luna-faq-ext-sonnet`, `always-luna`, `always-sonnet`, `best-mix-opus`, `always-opus`, `headline` (routed Sonnet 5.5 medium @0.98). Omit it to run router v3. |
| `--limit N` | Number of requests (default 12, stratified by type; 360 = the whole dev set) |
| `--seed S` | Seed for the request sample (default 20261101) |
| `--speed SEC` | Stage pacing per request (0 = as fast as possible) |
| `--rule` | Verdict rule highlighted in the progress bar and chart: `sol`, `opus`, `sol_and_opus` (default), `sol_or_opus` |
| `--no-color` | Plain-text fallback |
| `--export artifacts/STEM` | Writes `STEM.svg`, `STEM.html` and an asciinema v2 `STEM.cast` |

**Live mode (PAID, not used in rehearsals)**

| Flag | Effect |
|---|---|
| `--live` | Real Bedrock calls through the AWS profile in `config.json` (hero-main). The chosen model answers, then Sol and Opus judge. It routes on the cached router predictions. |
| `--confirm-paid` | Required for `--live`. |
| `--max-spend USD` | Required for `--live`. |

How live mode protects the budget:
- Without both `--confirm-paid` and `--max-spend`, `--live` refuses.
- Every call is written to `data/spend_ledger.jsonl`.
- Before each request, the run hard-stops if that request's worst-case cost would exceed `--max-spend` or the ledger budget.
- Nobody has run `--live` yet. It needs Luca's OK and a spend figure.

## Recorded output

- `artifacts/demo_no_nova.{svg,html,cast,png}`
- `../archive/demo/artifacts/demo_old_nova.{svg,html,cast}` (the Nova-inclusive recording; `demo_no_nova` replaced it)

These were produced by `--limit 12 --speed 0.6 --export ...` in replay mode at $0. Replay the cast with `asciinema play artifacts/demo_no_nova.cast`.

## Caveats to say out loud

- **Small samples.** The 12-request numbers have wide CIs. The authoritative figures are in the full-dev table, and those are still dev, in-sample; held-out has not been run.
- **Recorded latency.** Replayed latency is the latency recorded for each answer. The full-dev p50/p95 come from the clean latency pass.
