"""The recorded online loop (B): reads the committed live held-out run, $0, nothing is called.

This is the repo's real `cascade_online` and `v3_online` run (harness/live_loop.py, run `heldout-2026-11-30`): fresh answers
on the held-out items, Opus and Sol judging every answer, policy changes logged. It is NOT the v3+ ladder simulation
(web/v3plus_sim.py), which replays cached answers with a sampled judge. The two are shown apart on purpose.
"""
from __future__ import annotations

import json
from collections import Counter

from routing_demo.harness import live_loop as ll
from routing_demo.harness import live_run as L
from routing_demo.routers import router_replay as rr

RUN = "heldout-2026-11-30"
PAIRS = (("cascade", "cascade_online"), ("v3_L50", "v3_online"))


def _summary():
    p = L.run_dir(RUN) / "summary.json"
    return json.loads(p.read_text()) if p.is_file() else None


def build() -> dict:
    s = _summary()
    if not s:
        return {"available": False, "run": RUN, "reason": "The recorded live run is not on disk, so the online loop (B) cannot be shown."}
    out = {"available": True, "run": RUN, "spent_usd": s["spent_usd"], "routers": []}
    for offline, online in PAIRS:
        o, f = s["routers"].get(online), s["routers"].get(offline)
        if not o or not f:
            continue
        recs = [r for ds, _ in rr.DATASETS for r in L.read_jsonl(L.rec_path(RUN, online, ds))]
        gold = [r["pass"] for r in recs if r.get("pass") is not None]
        agreed = [r["judges"]["signal"] for r in recs if r["judges"]["agree"]]
        ev = L.read_jsonl(L.run_dir(RUN) / online / "policy_events.jsonl")
        if online == "cascade_online":
            kinds = Counter((e["param"], "up" if e["to"] > e["from"] else "down") for e in ev)
            moves = {f"{k[0]} {k[1]}": v for k, v in sorted(kinds.items())}
            rule = (f"per dataset, tau1 (tau2) moves by {ll.STEP} when the agreed pass rate of answers released at Luna (Sonnet) over the last "
                    f"{ll.WINDOW} signals leaves target ± {int(100 * ll.BAND)} pp")
        else:
            moves = {f"{e['dataset']}/{e['category']}": f"{e['from']} -> {e['to']}" for e in ev}
            rule = (f"starts from the frozen v3 L50 policy; a category moves one tier up, never down, when its agreed pass rate over the last "
                    f"{ll.WINDOW} signals falls more than {int(100 * ll.DRIFT_PP)} pp below the dev pass rate of the model it uses")
        j = sum(r["judge_usd"] for r in recs)
        out["routers"].append({
            "online": online, "offline": offline, "rule": rule, "events": len(ev), "moves": moves, "n": len(recs),
            "gold_pass": sum(gold) / max(1, len(gold)), "judges_agree": len(agreed) / max(1, len(recs)),
            "agreed_pass": sum(agreed) / max(1, len(agreed)), "answers_usd": sum(r["total_usd"] - r["judge_usd"] for r in recs), "judge_usd": j,
            "online_row": {"acc": o["mean_pass_rate_unweighted"], "usd": o["usd"], "mix": o["mix"]},
            "offline_row": {"acc": f["mean_pass_rate_unweighted"], "usd": f["usd"], "mix": f["mix"]},
        })
    out["notes"] = [
        "These are recorded held-out figures from a real run, not the ladder simulation. The online rows include the judges' cost in the run total; answer cost and judge cost are split here.",
        "Two judges from different providers (Opus and Sol): when they agree the verdict is a learning signal. When they disagree there is no signal; the protocol would escalate to Astra and Fable, or a human, and here it is only logged.",
        "Gold scores are recorded for the report only; the loop never reads them.",
        "Agreement is not correctness: two judges can agree and both be wrong.",
    ]
    return out
