"""Replay of v3+ (routers/ladder_router.py) on a stream built from a dataset's held-out items. $0, deterministic.

The stream reuses the cached Luna / Sonnet / Opus answers, so no model is called. The frozen v3 rule (gold or judge
source, dial position) gives the starting model per category and is the baseline that does not adapt. The judge is an
oracle on the cached answers (optionally wrong with probability judge_error); its own cost is not counted.

Two scenarios:
  steady  the held-out items in a seeded random order
  shift   the same items, ordered so that those the starting v3 model got wrong tend to come later: a synthetic
          difficulty drift built from gold labels. It shows what an online loop is for. It is not a measurement of real
          traffic.

These held-out items were already read by v1, v2 and v3, so this is a simulation of the mechanism, not a result.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict

from routing_demo.routers import router_replay as rr
from routing_demo.routers.ladder_router import LadderRouter, Params
from routing_demo.routers.v3 import ds_v3 as dev3
from routing_demo.web import versions

SCENARIOS = ("steady", "shift")
TOLERANCE_PP = (3, 5, 10)
JUDGE_ERROR_PCT = (0, 10, 20)
SEED = 20261202


def opus_dev_pass(ds: str) -> dict:
    """Opus pass rate per Decider category on the 150 dev items (no held-out item is read)."""
    ids, dec, ans, _ = dev3.dev_data(ds)
    by = defaultdict(list)
    for i in ids:
        by[dec[i]["pred"]].append(1.0 if ans["opus"][i]["pass"] else 0.0)
    return {c: sum(v) / len(v) for c, v in by.items()}


def simulate(ds: str, source: str = "gold", point: str = "L70", scenario: str = "shift", tol_pp: int = 5, err_pct: int = 0) -> dict:
    if scenario not in SCENARIOS or tol_pp not in TOLERANCE_PP or err_pct not in JUDGE_ERROR_PCT:
        raise ValueError("bad parameter")
    recs = versions.route_items("v3", ds, source, point)
    rule = versions.rule_for("v3", ds, source, point)
    ans = rr.answers(ds)
    ids = sorted(recs)
    order = random.Random(SEED)
    if scenario == "shift":
        key = {i: (0.6 if not ans[recs[i]["arm"]][i]["pass"] else 0.0) + order.random() for i in ids}
        ids.sort(key=key.get)
    else:
        order.shuffle(ids)

    od = opus_dev_pass(ds)
    floor = {c: max(0.0, od[c] - tol_pp / 100.0) for c in od}
    start = {c: rule.pick(c)[0] for c in rule.categories}
    router = LadderRouter(Params(floor=floor, start=start), random.Random(SEED + 1))
    judge, err = random.Random(SEED + 2), err_pct / 100.0
    n = len(ids)
    w = max(20, math.ceil(n / 12))

    cum = {k: 0.0 for k in ("v3", "plus", "opus")}
    cnt = {k: 0 for k in cum}
    win = {k: [0, 0.0] for k in cum}
    mix = {"luna": 0, "sonnet": 0, "opus": 0}
    late = {k: [0, 0, 0.0] for k in cum}       # items, passes, usd over the last half of the stream
    windows, events = [], []
    judged = explored = bumped = 0
    cat_n, cat_j = defaultdict(int), defaultdict(int)
    for idx, i in enumerate(ids):
        r = recs[i]
        d = router.decide(r["pred"], r["conf"])
        used = {"v3": ans[r["arm"]][i], "plus": ans[d.tier][i], "opus": ans["opus"][i]}
        cat_n[r["pred"]] += 1
        if not d.bumped and (d.explored or judge.random() < router.p.judge_rate):
            pi = (router.p.explore_rate if d.explored
                  else (1.0 - (router.p.explore_rate if d.base != "luna" else 0.0)) * router.p.judge_rate)
            p = bool(used["plus"]["pass"])
            router.feedback(r["pred"], d.tier, p if judge.random() >= err else (not p), 1.0 / pi)
            judged += 1
            cat_j[r["pred"]] += 1
        explored += d.explored
        bumped += d.bumped
        before = len(events)
        for mv in router.moves[before:]:
            events.append({"at": idx + 1, "category": mv[0], "from": mv[1], "to": mv[2], "why": mv[3], "quality": mv[4]})
        for k, a in used.items():
            ok, c = bool(a["pass"]), float(a["cost_usd"])
            cnt[k] += ok
            cum[k] += c
            win[k][0] += ok
            win[k][1] += c
            if idx >= n // 2:
                late[k][0] += 1
                late[k][1] += ok
                late[k][2] += c
        mix[d.tier] += 1
        if (idx + 1) % w == 0 or idx == n - 1:
            m = (idx + 1) - (windows[-1]["end"] if windows else 0)
            windows.append({"end": idx + 1, "n": m,
                            "acc": {k: win[k][0] / m for k in win}, "usd": {k: win[k][1] for k in win},
                            "cum_usd": dict(cum), "mix": dict(mix)})
            win = {k: [0, 0.0] for k in win}
            mix = {"luna": 0, "sonnet": 0, "opus": 0}
    by_cat = [{"category": c, "requests": cat_n[c], "judged": cat_j[c], "start": start[c], "final": ("luna", "sonnet", "opus")[router.rung[c]]}
              for c in sorted(start, key=lambda c: -cat_n[c])]
    notes = ["Simulation on cached answers, $0. Not a held-out result: these items were already read by v1, v2 and v3.",
             "The judge's own cost is not counted." + (" The shift scenario is a synthetic difficulty drift built from gold labels." if scenario == "shift" else "")]
    if not events:
        top = sum(1 for c in by_cat if c["start"] == "opus")
        notes.append(f"No category moved. {top} of {len(by_cat)} categories already start on Opus, which cannot move up, and a category moves only after "
                     f"{router.p.min_samples} judged verdicts on the model it uses (or, to move down, on the cheaper model it explores "
                 f"{router.p.explore_rate:.0%} of the time), so small categories rarely get there. That is the loop being cautious, not a fault.")
    tot = {k: {"acc": cnt[k] / n, "usd": cum[k], "acc_late": late[k][1] / max(1, late[k][0]), "usd_late": late[k][2]} for k in cum}
    return {"ds": ds, "label": versions.LABELS[ds], "source": source, "point": point, "scenario": scenario, "tolerance_pp": tol_pp,
            "judge_error_pct": err_pct, "judge": "oracle on the cached answers" + (f", wrong {err_pct}% of the time" if err_pct else ""),
            "n": n, "window": w, "windows": windows, "moves": events, "floors": {c: round(f, 3) for c, f in floor.items()},
            "start": start, "final": {c: ("luna", "sonnet", "opus")[r] for c, r in router.rung.items()},
            "totals": tot, "judged": judged, "explored": explored, "bumped": bumped,
            "params": {"explore_rate": router.p.explore_rate, "judge_rate": router.p.judge_rate, "window": router.p.window,
                       "min_samples": router.p.min_samples, "cooldown": router.p.cooldown, "margin": router.p.margin,
                       "conf_floor": router.p.conf_floor, "default_floor": router.p.default_floor},
            "notes": notes, "by_category": by_cat}
