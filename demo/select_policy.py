"""Policy-per-type selection with stratified k-fold cross-validation on DEV (zero model calls; refuses held-out).

The one reusable selection procedure. Run it now on the recorded dev answers, and again after any paid dev pass
(e.g. prompt-fix v2: --source v2). Only the version written with --freeze goes to held-out, exactly once.

Rule (same as whatif.composite): for each Decider type, the cheapest candidate policy whose dev quality on that type
is >= REL x always-Opus quality on that type. Judge-dependent policies (dynamic*, cascade) only on types whose
learning judge passed the 85% agreement gate.

Procedure:
  1. per-item outcomes: every candidate policy is replayed once over the full seeded dev stream (event_router.run);
     per request we keep (routed type, Sol verdict of the served answer, running cost = answers + learning judge).
     Static / always / cascade outcomes are per-item deterministic; dynamic ones carry state learned over the whole
     stream (small leakage, stated in the output; dynamic is never picked on today's data).
  2. stratified k-fold (default 5 folds x 5 repeats, stratified by routed type, fixed seed): select on k-1 folds,
     score the held-out fold. Mean +- sd and range of quality and cost (scaled to 360 requests) for the composite,
     static T 0.95 and always Opus; how often each type's pick is chosen.
  3. paired bootstrap CIs (items resampled, fixed seed) on the composite - static difference in quality and cost,
     both in-sample (full-dev pick) and out-of-fold (each item served by the pick made without its fold).

  uv run python select_policy.py cv                       # recorded dev answers
  uv run python select_policy.py cv --source v2           # after prompt_fix.py run (paid) -- same procedure
  uv run python select_policy.py cv --source v2 --freeze  # writes data/policy.frozen.<source>.json for held-out
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import subprocess
import time
from collections import Counter, defaultdict

import evalsets
import event_router as er
import whatif

TYPES = er.TYPES
K, REPEATS, SEED, BOOT = 5, 5, 20261031, 10000
OUT = {s: evalsets.DATA_DIR / f"select_policy.dev.{s}.json" for s in ("recorded", "v2")}
OUT_MD = {s: evalsets.DATA_DIR / f"select_policy.dev.{s}.md" for s in ("recorded", "v2")}
FROZEN = {s: evalsets.DATA_DIR / f"policy.frozen.{s}.json" for s in ("recorded", "v2")}
JUDGE_DEP = ("dynamic", "cascade")


def context(source: str = "recorded", set_name: str = "dev"):
    if set_name != "dev":
        raise SystemExit("refused: policy selection runs on the DEV set only (held-out is used once, frozen)")
    stream, dec, rec, p0, st, agr = er.dev_context("dev")
    if source == "v2":
        import prompt_fix
        b, l = prompt_fix.merged()
        rec = er.Recorded("dev", bench=b, lj=l)
    elif source != "recorded":
        raise SystemExit(f"unknown source {source}")
    return stream, dec, rec, p0, st, agr


def candidates(p0) -> dict:
    from dataclasses import replace
    off = replace(p0, filter_enabled=False)
    return {"always_small": ("always_small", None), "always_large": ("always_large", None),
            "static": ("static", None),
            **{f"static:{t}": (f"static:{t}", None) for t in whatif.STATIC_GRID if t != 0.95},
            "dynamic(cap .70)": ("dynamic", off), "dynamic(cap .95)": ("dynamic", replace(off, t_max=0.95)),
            "dynamic(cap .95, fast)": ("dynamic", replace(off, t_max=0.95, step=0.10, cooldown=1, min_samples=5,
                                                          judge_rate=0.3)),
            "cascade": ("cascade", None)}


def per_item(c) -> tuple[dict, dict]:
    """-> ({policy: {rid: (pass 0/1, running cost)}}, {rid: routed type}). One full-stream replay per policy, $0."""
    stream, dec, rec, p0, st, agr = c
    out, typ = {}, {}
    for name, (pol, params) in candidates(p0).items():
        log = er.run(stream, dec, rec, params or p0, st, {k: pol for k in TYPES}, None)
        d: dict[str, list] = defaultdict(lambda: [0, 0.0])
        for e in log.events:
            k = e["event"]
            if k == "RequestRouted":
                typ[e["request_id"]] = e["type"]
            elif k == "AnswerProduced":
                d[e["request_id"]][1] += e["cost_usd"]
            elif k == "JudgmentRecorded" and e["judge"] == "learning":
                d[e["request_id"]][1] += e["cost_usd"]
            elif k == "JudgmentRecorded" and e["judge"] == "final":
                d[e["request_id"]][0] = int(e["verdict"])
        out[name] = {r: tuple(v) for r, v in d.items()}
    return out, typ


def select(items: dict, typ: dict, ids, rel: float, gate: dict) -> dict:
    """Per type: cheapest policy with quality >= rel x always_large quality on these ids."""
    by_t = defaultdict(list)
    for r in ids:
        by_t[typ[r]].append(r)
    choice = {}
    for k in TYPES:
        rs = by_t.get(k, [])
        if not rs:
            choice[k] = "always_large"
            continue
        q = {n: sum(v[r][0] for r in rs) / len(rs) for n, v in items.items()}
        cost = {n: sum(v[r][1] for r in rs) for n, v in items.items()}
        target = rel * q["always_large"]
        ok = [n for n in items if q[n] >= target - 1e-12 and (gate.get(k) or not n.startswith(JUDGE_DEP))]
        choice[k] = min(ok, key=lambda n: (cost[n], -q[n], n))
    return choice


def score(items: dict, typ: dict, choice: dict, ids) -> tuple[float, float, list]:
    """(quality, cost per 360 requests, per-item [(pass, cost)]) of a policy-per-type on ids."""
    per = [items[choice[typ[r]]][r] for r in ids]
    n = len(per)
    return sum(p for p, _ in per) / n, sum(c for _, c in per) * 360 / n, per


def folds(ids: list, typ: dict, k: int, seed: int) -> list[list]:
    """Stratified by routed type: shuffle within type, deal round-robin."""
    rnd = random.Random(seed)
    out = [[] for _ in range(k)]
    i = 0
    for t in TYPES:
        g = sorted(r for r in ids if typ[r] == t)
        rnd.shuffle(g)
        for r in g:
            out[i % k].append(r)
            i += 1
    return out


def boot_ci(a: list, b: list, n: int = BOOT, seed: int = SEED) -> dict:
    """Paired bootstrap over items of mean(a) - mean(b); a, b are per-item values in the same order."""
    rnd = random.Random(seed)
    m = len(a)
    diffs = []
    for _ in range(n):
        s = [rnd.randrange(m) for _ in range(m)]
        diffs.append(sum(a[i] - b[i] for i in s) / m)
    diffs.sort()
    point = sum(x - y for x, y in zip(a, b)) / m
    return {"diff": point, "lo95": diffs[int(0.025 * n)], "hi95": diffs[int(0.975 * n) - 1],
            "p_le_0": sum(d <= 0 for d in diffs) / n}


def ms(xs):
    return {"mean": statistics.mean(xs), "sd": statistics.pstdev(xs), "min": min(xs), "max": max(xs)}


def cv(c, rel: float = whatif.RECOMMENDED_REL, k: int = K, repeats: int = REPEATS, seed: int = SEED,
       items=None) -> dict:
    stream = c[0]
    agr = c[5]
    gate = whatif.gate_ok(agr)
    items, typ = items or per_item(c)
    ids = [r["id"] for r in stream]
    fixed = {"static": {t: "static" for t in TYPES}, "always_opus": {t: "always_large" for t in TYPES}}
    full = select(items, typ, ids, rel, gate)
    res = {"rel": rel, "k": k, "repeats": repeats, "seed": seed, "gate": gate, "full_dev_pick": full}
    q_in, c_in, per_in = score(items, typ, full, ids)
    _, _, per_st = score(items, typ, fixed["static"], ids)
    res["in_sample"] = {"quality": q_in, "cost": c_in,
                        "vs_static_quality": boot_ci([p for p, _ in per_in], [p for p, _ in per_st]),
                        "vs_static_cost": boot_ci([x * 360 for _, x in per_in], [x * 360 for _, x in per_st])}
    rows = {n: {"q": [], "c": []} for n in ("composite", "static", "always_opus")}
    picks = {t: Counter() for t in TYPES}
    dq, dc = [], []
    oof = []   # out-of-fold, repeat 0: (composite pass, cost, static pass, cost) per item
    for rep in range(repeats):
        for fi, test in enumerate(folds(ids, typ, k, seed + rep)):
            ts = set(test)
            train = [r for r in ids if r not in ts]
            ch = select(items, typ, train, rel, gate)
            for t in TYPES:
                picks[t][ch[t]] += 1
            qc, cc, per_c = score(items, typ, ch, test)
            qs, cs, per_s = score(items, typ, fixed["static"], test)
            qo, co, _ = score(items, typ, fixed["always_opus"], test)
            for n, q, cst in (("composite", qc, cc), ("static", qs, cs), ("always_opus", qo, co)):
                rows[n]["q"].append(q)
                rows[n]["c"].append(cst)
            dq.append(qc - qs)
            dc.append(cc - cs)
            if rep == 0:
                oof += [(a[0], a[1], b[0], b[1]) for a, b in zip(per_c, per_s)]
    nf = k * repeats
    res["folds"] = {n: {"quality": ms(v["q"]), "cost_per_360": ms(v["c"])} for n, v in rows.items()}
    res["fold_diff_vs_static"] = {"quality": ms(dq), "cost_per_360": ms(dc),
                                  "folds_composite_cheaper": sum(x < 0 for x in dc), "n_folds": nf}
    res["pick_stability"] = {t: {p: n / nf for p, n in picks[t].most_common()} for t in TYPES}
    res["oof"] = {"quality": sum(x[0] for x in oof) / len(oof), "static_quality": sum(x[2] for x in oof) / len(oof),
                  "cost": sum(x[1] for x in oof), "static_cost": sum(x[3] for x in oof),
                  "vs_static_quality": boot_ci([x[0] for x in oof], [x[2] for x in oof]),
                  "vs_static_cost": boot_ci([x[1] * 360 for x in oof], [x[3] * 360 for x in oof])}
    res["caveats"] = [
        "DEV only. Held-out has not been opened; the frozen pick goes there once.",
        "Dynamic policies' per-item outcomes come from one full-stream replay (controller state learned on all dev "
        "items): a small leakage. Static, always and cascade outcomes are per item and leak-free.",
        "The 85% agreement gate is measured on all dev items (not re-measured per fold).",
        "Cost is the running cost (candidate answers + learning judge), scaled to 360 requests; the Sol final vote is "
        "harness-only and not counted.",
    ]
    return res


def md(res: dict, source: str) -> str:
    f = res["folds"]
    L = [f"## Policy per type: {res['k']}-fold x {res['repeats']} stratified CV on dev (source: {source}, $0)", "",
         f"Rule: cheapest policy per Decider type with quality >= {res['rel']:.2f} x always-Opus on that type; "
         "judge-dependent policies only where the agreement gate passes "
         f"({', '.join(t for t, g in res['gate'].items() if g) or 'none'}).", "",
         "| policy | quality, held-out folds (mean +- sd, range) | cost per 360 requests (mean +- sd, range) |",
         "|---|---|---|"]
    for n in ("composite", "static", "always_opus"):
        q, c = f[n]["quality"], f[n]["cost_per_360"]
        L.append(f"| {n} | {q['mean']:.1%} +- {q['sd']:.1%} ({q['min']:.1%}-{q['max']:.1%}) | "
                 f"${c['mean']:.3f} +- {c['sd']:.3f} ({c['min']:.3f}-{c['max']:.3f}) |")
    d = res["fold_diff_vs_static"]
    L += ["", f"Composite - static per fold: quality {d['quality']['mean']:+.1%} +- {d['quality']['sd']:.1%}; cost "
          f"${d['cost_per_360']['mean']:+.3f} +- {d['cost_per_360']['sd']:.3f} per 360; composite cheaper in "
          f"{d['folds_composite_cheaper']}/{d['n_folds']} folds.", "", "Pick stability (share of the "
          f"{d['n_folds']} fold selections):", ""]
    for t, v in res["pick_stability"].items():
        L.append(f"- {t}: " + ", ".join(f"{p} {s:.0%}" for p, s in v.items()))
    i, o = res["in_sample"], res["oof"]

    def ci(x, money=False):
        f_ = (lambda v: f"${v:+.3f}") if money else (lambda v: f"{v:+.1%}")
        return f"{f_(x['diff'])} [95% CI {f_(x['lo95'])}, {f_(x['hi95'])}]"
    L += ["", "Paired bootstrap (10,000 resamples of items), composite - static:", "",
          f"- in-sample (full-dev pick): quality {ci(i['vs_static_quality'])}; cost per 360 "
          f"{ci(i['vs_static_cost'], True)}",
          f"- out-of-fold (repeat 0, each item served by the pick made without its fold): quality "
          f"{ci(o['vs_static_quality'])}; cost per 360 {ci(o['vs_static_cost'], True)}", "",
          f"Full-dev pick: {res['full_dev_pick']}", "", *[f"- {c}" for c in res["caveats"]], ""]
    return "\n".join(L)


def git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=evalsets.DATA_DIR).stdout.strip()
    except Exception:
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["cv"])
    ap.add_argument("--set", default="dev")
    ap.add_argument("--source", default="recorded", choices=["recorded", "v2"])
    ap.add_argument("--rel", type=float, default=whatif.RECOMMENDED_REL)
    ap.add_argument("--k", type=int, default=K)
    ap.add_argument("--repeats", type=int, default=REPEATS)
    ap.add_argument("--freeze", action="store_true", help="write data/policy.frozen.<source>.json for the one held-out run")
    a = ap.parse_args()
    c = context(a.source, a.set)
    res = cv(c, a.rel, a.k, a.repeats)
    OUT[a.source].write_text(json.dumps(res, indent=1) + "\n")
    OUT_MD[a.source].write_text(md(res, a.source))
    print(OUT_MD[a.source].read_text())
    if a.freeze:
        inputs = hashlib.sha256(json.dumps(c[2].bench, sort_keys=True).encode() +
                                json.dumps(c[2].lj, sort_keys=True).encode()).hexdigest()
        FROZEN[a.source].write_text(json.dumps({
            "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "git_sha": git_sha(), "source": a.source,
            "rel": a.rel, "policy_by_type": res["full_dev_pick"], "dev_inputs_sha256": inputs,
            "cv_summary": {"folds": res["folds"], "pick_stability": res["pick_stability"]},
            "_rule": "Selected on dev only. Use this file unchanged for the single held-out run."}, indent=1) + "\n")
        print(f"frozen -> {FROZEN[a.source]}")


if __name__ == "__main__":
    main()
