"""Pre-talk benchmark: run every request on all 3 tiers, judge every answer, cache it.

This is Step 4 of the talk ("benchmark candidates") on the demo's 50 requests.
Output: data/benchmark.json  (per request x tier: answer, tokens, latency, cost, judge verdict)
         + a per-slice pass-rate table with 95% one-sided Wilson lower bounds.

Run:  uv run python benchmark.py            (skips entries already cached; safe to re-run)
"""
from __future__ import annotations

import json
import math
import pathlib
from concurrent.futures import ThreadPoolExecutor, as_completed

from models import CONFIG, ask, judge

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data" / "final_test_50.jsonl"
OUT = ROOT / "data" / "benchmark.json"
TIERS = list(CONFIG["models"])


def wilson_lower(passes: int, n: int, z: float = 1.645) -> float:
    if n == 0:
        return 0.0
    p = passes / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - m) / d


def run_one(row: dict, tier: str) -> dict:
    a = ask(tier, row["prompt"])
    v = judge(row["prompt"], a.text, row["slice"])
    return {"id": row["id"], "tier": tier, "slice": row["slice"], "text": a.text,
            "input_tokens": a.input_tokens, "output_tokens": a.output_tokens,
            "latency_ms": round(a.latency_ms, 1), "cost_usd": a.cost_usd,
            "pass": v["pass"], "reason": v["reason"]}


def rejudge(cache: dict, rows: dict) -> None:
    """Re-score cached answers with the current rubric (no new candidate calls)."""
    from models import RUBRIC_VERSION
    keys = [k for k, v in cache.items() if v.get("rubric") != RUBRIC_VERSION]
    print(f"re-judging {len(keys)} answers with rubric {RUBRIC_VERSION}")
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(judge, rows[cache[k]["id"]]["prompt"], cache[k]["text"], cache[k]["slice"]): k for k in keys}
        for i, f in enumerate(as_completed(futs), 1):
            k = futs[f]
            try:
                v = f.result()
                cache[k].update({"pass": v["pass"], "reason": v["reason"], "rubric": RUBRIC_VERSION})
            except Exception as e:
                print(k, "ERROR", e)
            if i % 20 == 0:
                OUT.write_text(json.dumps(cache, indent=1))
                print(f"{i}/{len(keys)}", flush=True)
    OUT.write_text(json.dumps(cache, indent=1))


def report(cache: dict) -> None:
    print("\nslice        tier    pass/n   rate   LCB95(one-sided)")
    for s in ["faq", "extraction", "reasoning", "ambiguous"]:
        for t in TIERS:
            items = [v for v in cache.values() if v["slice"] == s and v["tier"] == t]
            k = sum(v["pass"] for v in items)
            n = len(items)
            if n:
                print(f"{s:<12} {t:<7} {k:>2}/{n:<4} {k/n:6.0%}   {wilson_lower(k, n):.0%}")


def main() -> None:
    import sys
    from models import RUBRIC_VERSION
    rows = [json.loads(l) for l in DATA.read_text().splitlines() if l.strip()]
    cache = json.loads(OUT.read_text()) if OUT.exists() else {}
    if "--rejudge" in sys.argv:
        rejudge(cache, {r["id"]: r for r in rows})
        report(cache)
        return
    if "--report" in sys.argv:
        report(cache)
        return
    todo = [(r, t) for r in rows for t in TIERS if f"{r['id']}:{t}" not in cache]
    print(f"{len(todo)} calls to run ({len(cache)} cached)", flush=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(run_one, r, t): (r, t) for r, t in todo}
        for i, f in enumerate(as_completed(futs), 1):
            r, t = futs[f]
            try:
                res = f.result()
                res["rubric"] = RUBRIC_VERSION
                cache[f"{r['id']}:{t}"] = res
                print(f"[{i}/{len(todo)}] #{r['id']:>2} {t:<6} pass={res['pass']}", flush=True)
            except Exception as e:  # keep going; re-run fills the gaps
                print(f"[{i}/{len(todo)}] #{r['id']:>2} {t:<6} ERROR {e}", flush=True)
            if i % 10 == 0:
                OUT.write_text(json.dumps(cache, indent=1))
    OUT.write_text(json.dumps(cache, indent=1))
    report(cache)


if __name__ == "__main__":
    main()
