# Agents

Eval-driven LLM routing for the re:Invent 2026 chalk talk. Measured records live in `demo/data/` and the result markdown at the repo root (`BENCHMARK.md`, `RESULTS*.md`). Leave those files as they are. Design notes and the working log are under `docs/`; talk material is under `talk/`, `board/` and `video/`.

## Demo

Offline replay, no model calls, from the repo root:

```bash
./demo/launch-offline.sh
```

That path reads no environment variables. `uv run python demo.py act2` without `--offline` calls Bedrock and needs AWS credentials (`DEMO_AWS_PROFILE` overrides the profile name in `demo/config.json`). `DEMO_AWS_ACCOUNT_ID` is optional and is the only place an account id is read. Do not run the paid path unless the task says to. Act 1 needs the local Decider server (`demo/decider.sh`). Decider bundles default to `bundles/` under the repo root (`DEMO_BUNDLE_DIR` overrides the parent). The code licence is MIT, `LICENSE`.

The web UI for the router v3 replay is `./demo/launch-web.sh` (`127.0.0.1:8780`; Recorded mode is offline and free, Live mode calls Bedrock and is paid, so never arm it or POST to `/api/live/*` unless the task asks). Its tests are `demo/tests/test_web.py`.

A second offline CLI is `cd demo && uv run python cli.py run --config no-nova --speed 0`. See `demo/DEMO.md`.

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
