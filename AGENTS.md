# Agents

Eval-driven LLM routing for the re:Invent 2026 chalk talk. Measured records and offline-replay datasets live in `demo/data/` (including recorded live runs under `demo/data/live/heldout-2026-11-30/`, frozen static/cascade configs under `demo/data/live/`, and mock simulation outputs under `demo/data/sim/` so the demos replay offline without API calls), and the result markdown lives at the repo root (`BENCHMARK.md`, `RESULTS*.md`). Leave measured benchmark records as they are. Design notes and the working log are under `docs/`; talk material is under `talk/`, `board/` and `video/`.

## Demo

Offline replay, no model calls, from the repo root:

```bash
./demo/cli stage act2 --offline  # stage replay, $0 (./demo/cli with no arguments asks what to run)
./demo/app                       # web app, opens Recorded ($0); Live Bedrock is switched on and armed in the page
./demo/cli --help                # every subcommand; ./demo/cli doctor shows what can run here
```

That path reads no environment variables. `uv run python -m routing_demo.stage.demo act2` without `--offline` calls Bedrock and needs AWS credentials (`DEMO_AWS_PROFILE` overrides the profile name in `demo/config.json`). `DEMO_AWS_ACCOUNT_ID` is optional and is the only place an account id is read. Do not run the paid path unless the task says to. Paid: Live mode in `./demo/app` (once armed in the page), `./demo/cli stage act1|act2 --yes`, `./demo/run web --live` (once armed), `routing-demo stage` without `--offline`, `./demo/run setup` and `preflight`. Act 1 needs the local Decider server (`demo/decider.sh`). Decider bundles default to `bundles/` under the repo root (`DEMO_BUNDLE_DIR` overrides the parent). The code licence is MIT, `LICENSE`.

The web UI for the router replay (talk sequence with recorded live figures from `demo/data/live/heldout-2026-11-30/`, schema + Decider walkthrough, recorded online loop B, `v3+` online-loop simulation on cached answers, static/v1/v2/v3 replay, and a compare tab) is `./demo/app` (`127.0.0.1:8780`; Recorded mode is offline and free, Live mode calls Bedrock and is paid, so never arm it or POST to `/api/live/*` unless the task asks). Its tests are `demo/tests/test_web.py`, `test_web_versions.py`, `test_web_live_decider.py` and `test_ladder_router.py`. Two entry points: `./demo/app` (web; opens Recorded, every option including Live is set in the page) and `./demo/cli` (terminal; asks with no arguments, otherwise takes `routing-demo` subcommands). Both call `demo/run`; the config matrix is at the top of `demo/DEMO.md`.

A second offline CLI is `cd demo && uv run routing-demo run --config no-nova --speed 0`. See `demo/DEMO.md`.

## Code layout

The code is the `routing_demo` package in `demo/src/routing_demo/`, with one subpackage per router generation under `routers/`. Tree and one line per package: `demo/README.md`. Run modules as `uv run python -m routing_demo.<package>.<module>`.

## Tests and lint

From `demo/`:

```bash
uv sync --group dev --group data --group ifeval --group drop --frozen
uv run --group dev --group data --group ifeval --group drop pytest -q tests
```

From the repo root, the same ruff check as pre-commit and CI:

```bash
uvx ruff@0.14.8 check
```

`ruff.toml` checks unused imports, unused locals, empty f-strings, and redefined names (`F401`, `F841`, `F541`, `F811`). `demo/vendor/`, `video/`, and `archive/` are excluded. Do not reformat the tree.

## Paid calls and history

Scripts that say `--confirm-paid` or `collect` call Bedrock. Skip them unless the task explicitly asks. Do not rewrite git history and do not force-push. A secret found only in history is reported, not erased.
