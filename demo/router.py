"""Router: asks the local Strands Decider server which slice a request belongs to.

The decider returns a slice plus a confidence. Below the threshold we fall back
UP to the large model (never down). The router's own latency is measured so the
demo can include it in the routed timings.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import httpx

DECIDER_URL = "http://127.0.0.1:8765/v1/systemone"
SLICES = ["faq", "extraction", "reasoning"]
# Decider schema (strands_decider/schema.py): a `choice` question takes `criteria` = {option: description}.
QUESTION = "Which kind of customer-support request is this?"
CRITERIA = {
    "faq": "a simple question about store information, hours, shipping, returns, payments or account basics",
    "extraction": "the customer asks to pull specific fields or data out of a text they pasted",
    "reasoning": "needs multi-step analysis, a calculation, a comparison, policy interpretation or a judgement",
}


@dataclass
class Decision:
    slice: str
    confidence: float
    probs: dict[str, float]
    latency_ms: float


def classify(text: str, client: httpx.Client | None = None) -> Decision:
    own = client is None
    client = client or httpx.Client(timeout=60)
    try:
        body = {
            "state": text,
            "questions": {"slice": {"type": "choice", "instructions": QUESTION, "criteria": CRITERIA}},
        }
        t0 = time.perf_counter()
        r = client.post(DECIDER_URL, json=body)
        latency_ms = (time.perf_counter() - t0) * 1000
        r.raise_for_status()
        ans = r.json()["answers"]["slice"]
        return Decision(
            slice=ans["choice"],
            confidence=float(ans["confidence"]),
            probs=ans["probabilities"],
            latency_ms=latency_ms,
        )
    finally:
        if own:
            client.close()


if __name__ == "__main__":
    import json, sys
    d = classify(" ".join(sys.argv[1:]) or "What are your opening hours on Sunday?")
    print(json.dumps(d.__dict__, indent=2))
