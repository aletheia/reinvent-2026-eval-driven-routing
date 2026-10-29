"""Part 7 — Live demo (script.md, 0:40–0:47).

The terminal is a REAL run of `demo.py act1` / `demo.py act2` (captured with capture_term.py on 2026-10-27,
live Bedrock calls + local Strands Decider). Only the typing of the command is simulated.
Numbers spoken here are the ones on the recorded screen (−63% cost, p50 3.99 s → 0.96 s, p95 −3%, 90% → 88%).
"""
from __future__ import annotations

META = {"id": "part7", "number": 7, "title": "Live demo", "time": "0:40 – 0:47"}

TERM = ["act1", "act2"]


def board():
    return None


ITEMS = [
    {"say": "LUCA", "text":
        "What you'll see is the policy from the board, running for real. The router runs on this laptop, with no "
        "network. The models run on Amazon Bedrock: Nova Micro as the small one, Claude Haiku 4.5 as the medium, "
        "Claude Sonnet 4.5 as the large."},
    # ---------------------------------------------------------------- Act 1
    {"say": "LUCA", "term": {"Three requests": ["act1"]}, "text":
        "Three requests. Watch where each one goes, and how sure the router is."},
    {"wait_term": "act1", "caption": "Act 1: the router decides"},
    {"say": "LUCA", "text":
        "An easy FAQ. Confidence 0.98, above our threshold. It goes to the cheapest model."},
    {"say": "LUCA", "text":
        "Interpreting a legal guarantee. That's reasoning. Big model."},
    {"say": "LUCA", "text":
        "And this one is the interesting one. The router still picks a slice, because it has to, but its "
        "confidence is 0.30. Below our threshold. So we fall back up to the big model. That's the arrow on the board."},
    {"say": "OLIVIER", "text":
        "And 0.45 isn't a round number we liked. We ran the router on 50 labelled requests. It got all 48 clear "
        "ones right. The two ambiguous ones scored 0.30 and 0.23, and we put the threshold safely above them. "
        "The cost of that safety margin: one FAQ question falls back to Sonnet when it didn't need to. "
        "A bit more money, no quality risk."},
    # ---------------------------------------------------------------- Act 2
    {"say": "LUCA", "text":
        "Now the real test. The same 50 requests from our untouched test set, twice. Left: everything goes to "
        "Sonnet. Right: our policy. Before we press Enter, your guess: how much cheaper? And how much faster?"},
    {"pause": 3.0, "caption": "The room guesses. Olivier types the command…", "term": ["act2"]},
    {"pause": 10.0, "caption": "Cost and latency update live"},
    {"say": "LUCA", "text": "Look at cost first."},
    {"pause": 5.0, "caption": "Cost and latency update live"},
    {"say": "LUCA", "text":
        "Then median latency. Most requests are easy, and Nova Micro answers in well under a second."},
    {"pause": 3.0, "caption": "Cost and latency update live"},
    {"say": "LUCA", "text":
        "But look at p95, the slowest 5%. It barely moves. That's by design: the hard requests still go to "
        "Sonnet, and the router adds its own time. We only save where it's safe."},
    {"wait_term": "act2", "caption": "Waiting for the last requests…"},
    {"say": "LUCA", "text":
        "About 63% cheaper, and the typical answer came back about four times faster, router included."},
    {"say": "OLIVIER", "text":
        "Now three honesty points, because you should ask them. One: cost and latency are live. The pass-rate line "
        "is not live. It's replayed from our judge run on these same requests before the talk. Judging 100 answers "
        "live would take too long. The results are in the repo."},
    {"say": "OLIVIER", "text":
        "Two: these are 50 synthetic requests at public list prices. It's not a production claim."},
    {"say": "OLIVIER", "text":
        "Three: 50 is far too few to prove a floor. You can see the routed pass rate is 88% against 90% for "
        "Sonnet. On 50 requests that's one answer, and that's exactly the point of Part 4: on 30 FAQ requests, "
        "even 93% only gives you a lower bound of 82%. In production, you'd use a few hundred per slice."},
    {"say": "LUCA", "text":
        "So to get your number, run this on 500 requests from your own logs. The code is in the repo."},
]
