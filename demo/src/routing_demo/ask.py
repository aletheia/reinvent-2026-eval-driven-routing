"""`./demo/cli` with no arguments: ask what to run and with which settings, then run it through ./demo/run.

Standard library only, so it runs in the bare environment; the chosen command is exec'd through ./demo/run, which picks
the environment that command needs. Prompts go through an injectable input function so the questions are testable.
Paid choices (stage live) need a typed "yes"; the web app never arms Live mode from here (that stays in the page).
"""
from __future__ import annotations

import os
import shlex
import sys

from routing_demo import paths
from routing_demo.routers.router_replay import POINTS


WHAT = [
    ("replay", "Router replay: v3 (or v2) on the nine held-out sets, cached answers", "$0"),
    ("stage", "Stage demo, offline replay of the recorded Act 2 run", "$0"),
    ("app", "Web app: every option is set in the page (Recorded by default; Live is chosen and armed there)", "$0 until armed"),
    ("stage-live", "Stage demo, live on Amazon Bedrock (needs AWS credentials and the local Decider)", "PAID, act2 about $0.17"),
    ("doctor", "What can run on this machine", "$0, read-only"),
]


def _pick(input_fn, out, title: str, options: list[tuple[str, str]], default: str) -> str:
    out(title)
    for i, (key, line) in enumerate(options, 1):
        out(f"   [{i}] {line}")
    keys = [k for k, _ in options]
    valid = {**{str(i): k for i, k in enumerate(keys, 1)}, **{k.lower(): k for k in keys}}
    while True:
        raw = (input_fn(f"   choice [{keys.index(default) + 1}]: ") or "").strip().lower()
        if not raw:
            return default
        if raw in valid:
            return valid[raw]
        out(f"   '{raw}' is not one of the choices.")


def questions(input_fn=input, out=print) -> list[str] | None:
    """Ask, and return the routing-demo argv to run, or None when the user stopped at a paid confirmation."""
    out("Routing demo, terminal. Press Enter to accept the default in brackets.\n")
    what = _pick(input_fn, out, "1) What to run", [(k, f"{line}  ({cost})") for k, line, cost in WHAT], "replay")
    out("")
    if what == "replay":
        router = _pick(input_fn, out, "2) Router version", [("v3", "v3: lambda rule over Luna, Sonnet and Opus (the dial)"), ("v2", "v2: Luna or Opus per category, frozen tier map")], "v3")
        if router == "v2":
            return ["run", "--router", "v2"]
        out("")
        src = _pick(input_fn, out, "3) v3 tuned on", [("gold", "gold labels"), ("judge", "an LLM judge (no labels)")], "gold")
        out("")
        pt = _pick(input_fn, out, "4) Dial position(s)", [("L50,L80", "L50 and L80, the two points in the talk")] + [(p, p) for p in POINTS], "L50,L80")
        return ["run", "--router", "v3", "--source", src, "--point", pt]
    if what == "stage":
        return ["stage", "act2", "--offline"]
    if what == "app":
        return ["web", "--app"]
    if what == "doctor":
        return ["doctor"]
    act = _pick(input_fn, out, "2) Act", [("act2", "act2 (about $0.17)"), ("act1", "act1 (needs the local Decider)")], "act2")
    out("\nThis calls Amazon Bedrock and is billed to your AWS account; spend goes to data/spend_ledger.jsonl.")
    if (input_fn("   type yes to run it: ") or "").strip().lower() != "yes":
        out("Stopped. Nothing was called.")
        return None
    return ["stage", act, "--yes"]


def main(input_fn=input, out=print, execv=os.execv, is_tty=None) -> int:
    tty = sys.stdin.isatty() if is_tty is None else is_tty
    if not tty:
        out("./demo/cli asks its questions on a terminal. Without one, pass the settings: ./demo/cli --help")
        return 2
    try:
        argv = questions(input_fn, out)
    except (EOFError, KeyboardInterrupt):
        out("\nStopped. Nothing was run.")
        return 130
    if argv is None:
        return 1
    run = str(paths.DEMO_ROOT / "run")
    out(f"\nSame as: ./demo/cli {shlex.join(argv)}\n")
    execv(run, [run, *argv])
    return 0  # reached only when execv is replaced in tests
