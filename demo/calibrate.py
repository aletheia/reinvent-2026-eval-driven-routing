"""Choose the router's confidence threshold T from labelled data (the talk's method, applied to the router).

For each candidate T: requests with confidence >= T are routed by the predicted slice, the rest fall back to
Large. We want the LOWEST T (most traffic routed cheaper) such that accepted decisions are right >= TARGET
of the time AND no ambiguous request is accepted.

  uv run python calibrate.py            # needs the Decider server; writes T into config.json
  uv run python calibrate.py --dry-run  # print the table only

Caveat to say on stage: 50 requests is a tiny calibration set. Use a few hundred real labelled requests.
"""
from __future__ import annotations

import json
import pathlib
import sys

import httpx

from router import classify

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data" / "final_test_50.jsonl"
CFG = ROOT / "config.json"
OUT = ROOT / "data" / "router_decisions.json"
TARGET = 0.95
MARGIN = 0.10  # T must sit at least this far above the most confident ambiguous request (2 examples is not evidence)


def main() -> None:
    rows = [json.loads(l) for l in DATA.read_text().splitlines() if l.strip()]
    with httpx.Client(timeout=60) as http:
        classify("warm-up request", http)  # first call is slower than the warm median
        decs = []
        for r in rows:
            d = classify(r["prompt"], http)
            decs.append({"id": r["id"], "true": r["slice"], "pred": d.slice, "conf": d.confidence,
                         "probs": d.probs, "latency_ms": round(d.latency_ms, 1)})
            print(f"#{r['id']:>2} true={r['slice']:<10} pred={d.slice:<10} conf={d.confidence:.3f} {d.latency_ms:.0f}ms", flush=True)
    OUT.write_text(json.dumps(decs, indent=1))

    lat = sorted(d["latency_ms"] for d in decs)
    print(f"\nrouter latency: median {lat[len(lat)//2]:.0f} ms, p95 {lat[int(0.95*(len(lat)-1))]:.0f} ms")
    labelled = [d for d in decs if d["true"] != "ambiguous"]
    print(f"raw router accuracy (no threshold): {sum(d['pred']==d['true'] for d in labelled)}/{len(labelled)}")

    print("\n   T   routed  acc_routed  ambiguous_leaked")
    best = None
    for t in [round(x * 0.05, 2) for x in range(0, 20)]:
        acc = [d for d in decs if d["conf"] >= t]
        ok = [d for d in acc if d["true"] != "ambiguous"]
        leaked = sum(d["true"] == "ambiguous" for d in acc)
        a = sum(d["pred"] == d["true"] for d in ok) / len(ok) if ok else 0.0
        print(f"{t:4.2f}  {len(acc):>3}/{len(decs)}   {a:6.1%}      {leaked}")
        amb_max = max((d["conf"] for d in decs if d["true"] == "ambiguous"), default=0.0)
        if best is None and ok and a >= TARGET and leaked == 0 and t >= amb_max + MARGIN:
            best = t
    print(f"\nchosen T = {best} (lowest T with accepted accuracy >= {TARGET:.0%}, no ambiguous request accepted, and >= {MARGIN} above the most confident ambiguous one)")
    if best is not None and "--dry-run" not in sys.argv:
        cfg = json.loads(CFG.read_text())
        cfg["policy"]["confidence_threshold"] = best
        cfg["policy"]["_threshold_note"] = f"Set by calibrate.py on {len(decs)} labelled requests (target {TARGET:.0%})."
        CFG.write_text(json.dumps(cfg, indent=2) + "\n")
        print("written to config.json")


if __name__ == "__main__":
    main()
