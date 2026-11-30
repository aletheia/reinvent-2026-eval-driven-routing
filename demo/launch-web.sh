#!/usr/bin/env bash
# Launch the web UI for router v3.
# Recorded mode (default): offline, no model calls, no AWS credentials, $0.
# Live mode: off until you arm it in the browser with a spend cap; then it calls Amazon Bedrock and costs real money.
#
# Works from any current directory. macOS (zsh or bash) and Linux.
#   ./demo/launch-web.sh                 # opens http://127.0.0.1:8780
#   ./demo/launch-web.sh --port 9000     # another port
#   ./demo/launch-web.sh --no-open       # do not open a browser tab
#
# Recorded mode needs the Python standard library only. Live mode needs boto3 (and httpx for the local Decider
# client), which uv installs into a throwaway environment; the project dependencies are not installed.
# Live mode: type your AWS profile name in the page (or set DEMO_AWS_PROFILE). With none, boto3's default credential
# chain applies (AWS_PROFILE, AWS_ACCESS_KEY_ID/SECRET, SSO default, instance role). Region: demo/config.json or DEMO_AWS_REGION.
# It needs Python 3.10 or newer: uv provides one if the system has none (first run needs the network then).
# Env vars read by the server (all optional): DEMO_AWS_PROFILE, DEMO_AWS_REGION, DEMO_AWS_ACCOUNT_ID.
# The server binds to 127.0.0.1. Recorded mode is read-only; live POSTs need a per-process token.
set -euo pipefail

# Own directory, even when the path to this file is relative.
CDPATH= cd "$(dirname "$0")"

if [ -x "${HOME}/.local/bin/uv" ]; then
  PATH="${HOME}/.local/bin:${PATH}"
  export PATH
fi

if command -v uv >/dev/null 2>&1; then
  exec uv run --no-project --python ">=3.10" --with "boto3==1.40.*" --with "httpx==0.28.*" python web/server.py "$@"
elif command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
  exec python3 web/server.py "$@"
fi
printf '%s\n' \
  "Neither uv nor Python 3.10+ is on PATH. Install uv, open a new terminal, then run this script again:" \
  "  curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
exit 1
