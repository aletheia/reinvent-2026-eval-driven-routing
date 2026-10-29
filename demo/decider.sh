#!/usr/bin/env bash
# Start / stop / check the local Strands Decider server (the demo's router).
#   ./decider.sh start    start in the background (localhost only) and wait until it answers
#   ./decider.sh stop     stop it
#   ./decider.sh status   is it running?
# The server keeps running after this script ends, so you don't need a separate terminal tab.
# Log: logs/decider.log. The "causal_conv1d ... falling back" line in it is a harmless warning (NVIDIA-only package).
set -euo pipefail
cd "$(dirname "$0")"

MODEL="StrandsAgents/strands-decider-2B-qwen3.5-v1-2610"
PORT=8765
LOG="logs/decider.log"
PIDFILE="logs/decider.pid"
mkdir -p logs

listening() { lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; }

our_pid() {
  # Prints the PID only if the pid file points at a live strands-decider process.
  [ -f "$PIDFILE" ] || return 1
  local pid; pid="$(cat "$PIDFILE")"
  ps -p "$pid" -o command= 2>/dev/null | grep -q "strands-decider serve" || return 1
  echo "$pid"
}

case "${1:-status}" in
  start)
    if listening; then echo "Decider: already running on 127.0.0.1:$PORT -- nothing to do, you're ready (stop it with: ./decider.sh stop)"; exit 0; fi
    echo "Decider: starting (loading the model takes ~10-60 s)..."
    : > "$LOG"
    # Bound to 127.0.0.1 only: nothing outside this laptop can reach it.
    nohup uv run strands-decider serve "$MODEL" --host 127.0.0.1 --port "$PORT" --device mps >> "$LOG" 2>&1 &
    echo $! > "$PIDFILE"
    for _ in $(seq 1 90); do
      if grep -q "Application startup complete" "$LOG" && listening; then
        echo "Decider: running on 127.0.0.1:$PORT (log: $LOG)"; exit 0
      fi
      if ! ps -p "$(cat "$PIDFILE")" >/dev/null 2>&1; then
        echo "Decider: FAILED to start. Last lines of $LOG:"; tail -20 "$LOG"; exit 1
      fi
      sleep 2
    done
    echo "Decider: not ready after 3 min. Last lines of $LOG:"; tail -20 "$LOG"; exit 1
    ;;
  stop)
    if pid="$(our_pid)"; then
      # uv runs the server as a child process: stop the children first, then uv itself.
      pkill -TERM -P "$pid" 2>/dev/null || true
      kill -TERM "$pid" 2>/dev/null || true
      for _ in $(seq 1 15); do listening || break; sleep 1; done
      rm -f "$PIDFILE"
      echo "Decider: stopped"
    elif listening; then
      echo "Decider: something is listening on $PORT but it wasn't started by this script. Stop it where you started it (Ctrl+C)."
      exit 1
    else
      echo "Decider: not running"
    fi
    ;;
  status)
    if listening; then echo "Decider: running on 127.0.0.1:$PORT"; else echo "Decider: not running"; exit 1; fi
    ;;
  *)
    echo "usage: $0 start|stop|status"; exit 2
    ;;
esac
