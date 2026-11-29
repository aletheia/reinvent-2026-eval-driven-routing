#!/usr/bin/env bash
# Launch the stage demo from a clean checkout. Offline replay only.
#
# From the repo root:
#   ./demo/launch-offline.sh
#
# Prereqs: uv (https://docs.astral.sh/uv/) and Python 3.12 (demo/.python-version).
# The first run needs the network so uv can install this directory from uv.lock.
#
# Env vars read by this script: none.
# DEMO_AWS_PROFILE, AWS_PROFILE, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY,
# AWS_SESSION_TOKEN, and AWS_REGION are not read. The paid live path
# (`uv run python demo.py act2`, without --offline) is what needs them.
# This script does not call AWS and does not start the Decider server.
#
# Expected: exit 0 after about 45 seconds. The table title contains
# "OFFLINE REPLAY of run recorded 2026-10-27 08:11", with cost, p50 and p95
# latency, a cached pass rate, and the routing mix.
#
# Same replay once the environment is already synced:
#   uv run python demo.py act2 --offline
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is required. Install it from https://docs.astral.sh/uv/ and re-run ./demo/launch-offline.sh" >&2
  exit 1
fi

uv sync --frozen
exec uv run python demo.py act2 --offline
