#!/usr/bin/env bash
# Launch the stage demo from a clean checkout. Offline replay only.
#
# Works from any current directory. macOS (zsh or bash) and Linux.
#   ./demo/launch-offline.sh
#   /path/to/repo/demo/launch-offline.sh
#
# Prereqs: uv (https://docs.astral.sh/uv/). Python 3.12 comes from
# .python-version; uv downloads it on the first run if it is missing.
# The first run needs the network so uv can install this directory from uv.lock.
#
# Env vars read by this script: none.
# DEMO_AWS_PROFILE, DEMO_AWS_ACCOUNT_ID, AWS_PROFILE, AWS_ACCESS_KEY_ID,
# AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN, and AWS_REGION are not read.
# The paid live path (`uv run python demo.py act2`, without --offline) is
# what needs AWS credentials. This script does not call AWS and does not
# start the Decider server.
#
# Expected: exit 0 after about 45 seconds. The table title contains
# "OFFLINE REPLAY of run recorded 2026-10-27 08:11".
set -euo pipefail

# Own directory, even when the path to this file is relative.
# CDPATH is cleared so cd cannot jump to another directory of the same name.
CDPATH= cd "$(dirname "$0")"

if ! command -v uv >/dev/null 2>&1; then
  if [ -x "${HOME}/.local/bin/uv" ]; then
    PATH="${HOME}/.local/bin:${PATH}"
    export PATH
  fi
fi
if ! command -v uv >/dev/null 2>&1; then
  printf '%s\n' \
    "uv is not on PATH. Install it, open a new terminal, then run this script again:" \
    "  curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
  exit 1
fi

uv sync --frozen
exec uv run python demo.py act2 --offline
