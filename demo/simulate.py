"""Sequential evaluation harness: static vs dynamic routing vs always-small vs always-Sonnet, same stream.

Every strategy sees the SAME requests in the SAME fixed order (seeded permutation) and must decide before
any feedback for that request exists. Per step we log the tier, cost, the final score, and for the dynamic
router its thresholds T_k, then write cumulative cost/quality curves to CSV (plot with plot_curves.py).

Final scoring uses the dataset's reference-based verdicts (benchmark.<set>.json, rubric with labels). The
dynamic router learns ONLY from the label-free judge on its sampled responses (models.LABEL_FREE_RUBRIC);
it is handed (predicted type, confidence) to decide and (type, tier, verdict) as feedback, never an item.

Scenarios
  stream   the whole set in a seeded random order
  shift    traffic shift: Banking77 FAQ stream -> GSM8K burst -> Banking77 FAQ again (held-out/dev items)

Backends (where answers, costs and verdicts come from)
  mock     deterministic SIMULATION (no network): simulated router, answers, verdicts. For tests and dry runs.
  replay   cached answers + reference verdicts from benchmark.<set>.json, cached router decisions; label-free
           judge verdicts cached in data/judge_free.<set>.json. Missing label-free verdicts are fetched from the
           judge only with --allow-calls (PAID). No candidate calls.

  uv run python simulate.py --backend mock --scenario stream --set heldout    # dry run, no calls
  uv run python simulate.py --backend mock --scenario shift  --set heldout
  uv run python simulate.py --estimate --set heldout                          # call counts for a real run
  uv run python simulate.py tune --backend mock                               # tune initial params on DEV only
  uv run python simulate.py --backend replay --scenario stream --set heldout --allow-calls   # real (judge only)
  uv run python simulate.py decide --set heldout   # cache Decider decisions (4-type question), local, free
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import random
import statistics
from dataclasses import dataclass, replace

import evalsets
from dynamic_router import DynamicRouter, Params

SIM_DIR = evalsets.DATA_DIR / "sim"
TYPES = ["faq", "extraction", "reasoning", "out_of_scope"]
DYN_DECISIONS = {k: evalsets.DATA_DIR / f"router_decisions.dynamic.{k}.json" for k in ("dev", "heldout")}
JUDGE_FREE = {k: evalsets.DATA_DIR / f"judge_free.{k}.json" for k in ("dev", "heldout")}
TUNED = evalsets.DATA_DIR / "dynamic_params.dev_calib_v1.json"


def _u(*parts) -> float:
    """Deterministic uniform [0,1) from a key (mock backend only)."""
    h = hashlib.sha256(":".join(map(str, parts)).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2 ** 64


@dataclass
class Resp:
    text: str
    cost: float
    latency_ms: float
    key: str            # opaque cache key, never shown to the router


# ------------------------------------------------------------------ backends
class MockBackend:
    """SIMULATION. Pass probabilities per (source, tier) are made-up but plausible (ordered small < medium < large
    except where the live50 benchmark suggested otherwise). Used for tests and to exercise the harness."""
    P = {"banking77": (0.86, 0.93, 0.95), "clinc150": (0.80, 0.90, 0.93),
         "gsm8k": (0.55, 0.88, 0.94), "cuad": (0.45, 0.86, 0.89), "synthetic": (0.60, 0.92, 0.94)}
    OUT_TOK = {"faq": 70, "out_of_scope": 70, "extraction": 120, "reasoning": 300}
    JUDGE_FLIP = 0.05  # label-free judge disagrees with the final verdict 5% of the time

    def __init__(self, seed: int):
        from models import CONFIG
        self.cfg, self.seed = CONFIG, seed
        self.judge_calls = 0
        self.judged: set[str] = set()

    def _pass(self, item, tier) -> bool:
        p = self.P[item["source"]][["small", "medium", "large"].index(tier)]
        return _u(self.seed, "pass", item["id"], tier) < p

    def respond(self, item, tier) -> Resp:
        m = self.cfg["models"][tier]
        cost = ((len(item["prompt"]) / 4 + 90) * m["in"] + self.OUT_TOK.get(item["slice"], 150) * m["out"]) / 1e6
        lat = {"small": 700, "medium": 2300, "large": 3800}[tier] * (0.6 + _u(self.seed, "lat", item["id"], tier))
        # the "answer text" carries the simulated quality, as a real answer carries its real quality
        return Resp(f"<mock answer pass={self._pass(item, tier)}>", cost, lat, f"{item['id']}:{tier}")

    def final_pass(self, item, tier) -> bool:   # harness only (labels)
        return self._pass(item, tier)

    def judge_free(self, prompt: str, resp: Resp, type_: str) -> bool:
        """Label-free judge: sees request, answer, predicted type. Mock: reads the answer, flips 5%."""
        self.judge_calls += 1
        self.judged.add(resp.key)
        truth = "pass=True" in resp.text
        return truth if _u(self.seed, "judge", resp.key) >= self.JUDGE_FLIP else not truth


class ReplayBackend:
    def __init__(self, set_name: str, allow_calls: bool):
        self.bench = json.loads(evalsets.BENCHMARK_OUT[set_name].read_text())
        self.jf_path = JUDGE_FREE[set_name]
        self.jf = json.loads(self.jf_path.read_text()) if self.jf_path.exists() else {}
        self.allow = allow_calls
        self.judge_calls = 0
        self.judged: set[str] = set()

    def respond(self, item, tier) -> Resp:
        b = self.bench.get(f"{item['id']}:{tier}")
        if b is None:
            raise SystemExit(f"no cached answer for {item['id']}:{tier}; run benchmark.py --set <set> first")
        return Resp(b["text"], b["cost_usd"], b["latency_ms"], f"{item['id']}:{tier}")

    def final_pass(self, item, tier) -> bool:
        return bool(self.bench[f"{item['id']}:{tier}"]["pass"])

    def judge_free(self, prompt: str, resp: Resp, type_: str) -> bool:
        from models import LABEL_FREE_RUBRIC
        k = f"{resp.key}:{type_}"
        self.judged.add(resp.key)
        if k not in self.jf:
            if not self.allow:
                raise SystemExit(f"label-free verdict {k} not cached; re-run with --allow-calls (paid judge call)")
            from models import judge
            v = judge(prompt, resp.text, type_, expected=None, rubric_key=LABEL_FREE_RUBRIC[type_])
            self.jf[k] = v["pass"]
            self.judge_calls += 1
            self.jf_path.write_text(json.dumps(self.jf, indent=0))
        return bool(self.jf[k])


# ------------------------------------------------------------------ router decisions
def mock_decisions(rows: list[dict], seed: int) -> dict[str, dict]:
    """SIMULATED router (mock backend only): uses the label to fake a noisy classifier. Real runs use the Decider."""
    true_type = {"banking77": "faq", "clinc150": "out_of_scope", "gsm8k": "reasoning", "cuad": "extraction",
                 "synthetic": "extraction"}
    acc = {"banking77": 0.93, "clinc150": 0.6, "gsm8k": 0.9, "cuad": 0.95, "synthetic": 0.95}
    out = {}
    for r in rows:
        t = true_type.get(r["source"], r["slice"])
        right = _u(seed, "racc", r["id"]) < acc.get(r["source"], 0.9)
        pred = t if right else TYPES[int(_u(seed, "rwrong", r["id"]) * 4)]
        conf = 0.55 + 0.45 * _u(seed, "rconf", r["id"]) if right else 0.25 + 0.4 * _u(seed, "rconf", r["id"])
        out[r["id"]] = {"pred": pred, "conf": round(conf, 4), "latency_ms": 280.0}
    return out


def decider_decisions(set_name: str, rows: list[dict]) -> dict[str, dict]:
    """Run the local Decider with the 4-type question, cached. Free (local), needs the Decider server."""
    path = DYN_DECISIONS[set_name]
    cache = json.loads(path.read_text()) if path.exists() else {}
    todo = [r for r in rows if r["id"] not in cache]
    if todo:
        import httpx
        from router import CRITERIA_DYNAMIC, classify
        with httpx.Client(timeout=60) as http:
            classify("warm-up request", http, CRITERIA_DYNAMIC)
            for i, r in enumerate(todo, 1):
                d = classify(r["prompt"], http, CRITERIA_DYNAMIC)
                cache[r["id"]] = {"pred": d.slice, "conf": d.confidence, "probs": d.probs,
                                  "latency_ms": round(d.latency_ms, 1)}
                if i % 25 == 0:
                    path.write_text(json.dumps(cache, indent=0))
                    print(f"{i}/{len(todo)}", flush=True)
        path.write_text(json.dumps(cache, indent=0))
    return cache


# ------------------------------------------------------------------ scenarios
def order(rows: list[dict], scenario: str, seed: int) -> list[dict]:
    rng = random.Random(f"{seed}:order:{scenario}")
    if scenario == "stream":
        rows = sorted(rows, key=lambda r: r["id"])
        rng.shuffle(rows)
        return rows
    if scenario == "shift":
        faq = sorted((r for r in rows if r["source"] == "banking77"), key=lambda r: r["id"])
        gsm = sorted((r for r in rows if r["source"] == "gsm8k"), key=lambda r: r["id"])
        rng.shuffle(faq)
        rng.shuffle(gsm)
        half = len(faq) // 2
        burst = gsm[: max(1, len(gsm) // 2)]
        return faq[:half] + burst + faq[half:]
    raise SystemExit(f"unknown scenario {scenario}")


# ------------------------------------------------------------------ strategies
def static_tier(pred: str, conf: float, t: float, policy: dict) -> str:
    """Same rule as demo.route: below T -> fallback UP; a type without a policy entry -> fallback."""
    if conf < t:
        return policy["fallback"]
    return policy.get(pred, policy["fallback"])


def run(rows: list[dict], decisions: dict, backend, params: Params, static_t: float, policy: dict,
        strategies=("always_small", "always_large", "static", "dynamic")) -> tuple[list[dict], dict]:
    log: list[dict] = []
    summary: dict = {}
    for strat in strategies:
        dyn = DynamicRouter(params, random.Random(f"{params.seed}:dynamic")) if strat == "dynamic" else None
        pending: list[tuple[int, str, str, bool]] = []
        cum_cost = cum_pass = 0.0
        tiers: dict[str, int] = {}
        judged = explored = 0
        for step, item in enumerate(rows, 1):
            d = decisions[item["id"]]
            pred, conf = d["pred"], d["conf"]          # router features: the only per-request input to routing
            router_ms = 0.0
            dec = None
            if strat == "always_small":
                tier = "small"
            elif strat == "always_large":
                tier = "large"
            elif strat == "static":
                tier, router_ms = static_tier(pred, conf, static_t, policy), d.get("latency_ms", 0.0)
            else:
                dec = dyn.decide(pred, conf)
                tier, router_ms = dec.tier, d.get("latency_ms", 0.0)
            resp = backend.respond(item, tier)
            ok = backend.final_pass(item, tier)        # labels: final scoring only, never fed back
            if dec is not None:
                explored += dec.explored
                if dec.judge:
                    judged += 1
                    verdict = backend.judge_free(item["prompt"], resp, dec.type)
                    pending.append((step + params.feedback_delay, dec.type, tier, verdict))
                still = []
                for due, ty, ti, v in pending:
                    if due <= step:
                        dyn.feedback(ty, ti, v)        # after the decision for this step was made
                    else:
                        still.append((due, ty, ti, v))
                pending = still
            cum_cost += resp.cost
            cum_pass += ok
            tiers[tier] = tiers.get(tier, 0) + 1
            row = {"strategy": strat, "step": step, "id": item["id"], "source": item["source"], "slice": item["slice"],
                   "cluster": item["cluster"], "pred": pred, "conf": round(conf, 4), "tier": tier,
                   "explored": int(bool(dec and dec.explored)), "judged": int(bool(dec and dec.judge)),
                   "pass": int(ok), "cost": resp.cost, "latency_ms": round(resp.latency_ms + router_ms, 1),
                   "cum_cost": cum_cost, "cum_quality": cum_pass / step}
            for k in TYPES:
                row[f"T_{k}"] = dyn.t[k] if dyn else (static_t if strat == "static" else "")
            log.append(row)
        lat = [r["latency_ms"] for r in log if r["strategy"] == strat]
        summary[strat] = {"n": len(rows), "cost": cum_cost, "quality": cum_pass / len(rows), "tiers": tiers,
                          "p50_ms": statistics.median(lat), "judged": judged, "explored": explored,
                          "final_T": dict(dyn.t) if dyn else None, "T_moves": len(dyn.moves) if dyn else None}
    return log, summary


def write_csv(log: list[dict], path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]))
        w.writeheader()
        w.writerows(log)


def load_params(set_name: str, use_tuned: bool) -> Params:
    p = Params.from_config()
    if use_tuned and TUNED.exists():
        p = replace(p, **json.loads(TUNED.read_text())["params"])
    return p


def static_threshold() -> float:
    from models import CONFIG
    if evalsets.THRESHOLD_FILE.exists():
        return json.loads(evalsets.THRESHOLD_FILE.read_text())["threshold"]
    return CONFIG["policy"]["confidence_threshold"]


def get_decisions(args, rows):
    if args.backend == "mock":
        return mock_decisions(rows, args.seed)
    path = DYN_DECISIONS[args.set]
    if not path.exists():
        raise SystemExit(f"{path.name} missing: run `uv run python simulate.py decide --set {args.set}` (local Decider)")
    return json.loads(path.read_text())


def make_backend(args):
    return MockBackend(args.seed) if args.backend == "mock" else ReplayBackend(args.set, args.allow_calls)


# ------------------------------------------------------------------ tuning (dev only)
GRID = {"step": [0.01, 0.02, 0.05], "window": [20, 30, 50], "margin": [0.02, 0.03, 0.05], "t0": [0.40, 0.45, 0.55]}


def tune(args) -> None:
    if args.set != "dev":
        raise SystemExit("refused: dynamic-router parameters may only be tuned on the dev set")
    from models import CONFIG
    rows = evalsets.load("dev")
    decisions = get_decisions(args, rows)
    base = Params.from_config(seed=args.seed)
    stream = order(rows, "stream", args.seed)
    results = []
    for step, window, margin, t0 in itertools.product(*GRID.values()):
        p = replace(base, step=step, window=window, margin=margin, min_samples=max(5, window // 2),
                    t_init={k: t0 for k in base.types})
        _, s = run(stream, decisions, make_backend(args), p, static_threshold(), CONFIG["policy"], ("dynamic",))
        results.append({"step": step, "window": window, "margin": margin, "t0": t0, **{k: s["dynamic"][k] for k in ("cost", "quality")}})
    ok = [r for r in results if r["quality"] >= base.floor] or sorted(results, key=lambda r: -r["quality"])[:1]
    best = min(ok, key=lambda r: r["cost"])
    params = {"step": best["step"], "window": best["window"], "margin": best["margin"],
              "min_samples": max(5, best["window"] // 2), "t_init": {k: best["t0"] for k in base.types}}
    print(json.dumps({"best": best, "grid_size": len(results)}, indent=1))
    if args.backend == "mock":
        print("mock backend: NOT written (tuning on simulated data would be meaningless). Use --backend replay.")
        return
    TUNED.write_text(json.dumps({"tuned_on": "dev", "backend": args.backend, "objective": "min cost s.t. quality >= floor",
                                 "params": params, "grid": results}, indent=1) + "\n")
    print(f"written {TUNED.name}")


# ------------------------------------------------------------------ estimate
def estimate(args) -> None:
    from models import CONFIG
    rows = evalsets.load(args.set)
    p = load_params(args.set, True)
    log, summ = run(order(rows, "stream", args.seed), mock_decisions(rows, args.seed), MockBackend(args.seed), p,
                    static_threshold(), CONFIG["policy"])
    pairs = {(r["id"], r["tier"]) for r in log}
    cost_pairs = {}
    for r in log:
        cost_pairs[(r["id"], r["tier"])] = r["cost"]
    n = len(rows)
    print(f"set={args.set}, {n} requests, 4 strategies, one full sequential pass each (estimates from a mock run)")
    print(f"  router: {n} local Decider calls (cached once, reused by static + dynamic; free, Mac mps)")
    print(f"  served responses: {4 * n} ({len(pairs)} distinct request x tier pairs, <= {3 * n})")
    print(f"  label-free judge calls (dynamic learning signal): ~{summ['dynamic']['judged']} "
          f"(judge_rate {p.judge_rate:.0%} + explored {summ['dynamic']['explored']})")
    print(f"  if benchmark.{args.set} cache is complete (replay): 0 candidate calls, 0 final-scoring judge calls, "
          f"~{summ['dynamic']['judged']} judge calls total")
    print(f"  if starting cold: {len(pairs)} candidate Bedrock calls + {len(pairs)} reference judge calls + "
          f"~{summ['dynamic']['judged']} label-free judge calls; candidate cost ~${sum(cost_pairs.values()):.2f} "
          f"at config.json prices (judge price not in repo)")
    print(f"  traffic-shift scenario adds 0 calls (its items are a subset of the {args.set} set, cached)")


def main() -> None:
    from models import CONFIG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="run", choices=["run", "tune", "decide"])
    ap.add_argument("--set", choices=["dev", "heldout"], default="heldout")
    ap.add_argument("--scenario", choices=["stream", "shift"], default="stream")
    ap.add_argument("--backend", choices=["mock", "replay"], default="mock")
    ap.add_argument("--allow-calls", action="store_true", help="replay: fetch missing label-free verdicts (PAID judge)")
    ap.add_argument("--static-t", type=float, help="static router threshold (default: dev threshold file, else config 0.45)")
    ap.add_argument("--no-tuned", action="store_true", help="ignore data/dynamic_params.dev_calib_v1.json")
    ap.add_argument("--seed", type=int, default=CONFIG["dynamic_router"]["seed"])
    ap.add_argument("--estimate", action="store_true")
    a = ap.parse_args()
    if a.cmd == "tune":
        if a.set == "heldout" and "--set" not in __import__("sys").argv:
            a.set = "dev"
        return tune(a)
    if a.cmd == "decide":
        decider_decisions(a.set, evalsets.load(a.set))
        return
    if a.estimate:
        return estimate(a)
    rows = evalsets.load(a.set)
    stream = order(rows, a.scenario, a.seed)
    params = load_params(a.set, not a.no_tuned)
    st = a.static_t if a.static_t is not None else static_threshold()
    log, summary = run(stream, get_decisions(a, rows), make_backend(a), params, st, CONFIG["policy"])
    stem = f"{a.scenario}.{a.set}.{a.backend}"
    write_csv(log, SIM_DIR / f"{stem}.csv")
    (SIM_DIR / f"{stem}.summary.json").write_text(json.dumps({"static_T": st, "params": params.__dict__,
                                                               "summary": summary}, indent=1, default=str))
    tag = "SIMULATED (mock backend)" if a.backend == "mock" else "replay of cached benchmark answers"
    print(f"{stem}: {len(stream)} requests · {tag} · static T = {st}")
    print(f"{'strategy':<14}{'cost $':>9}{'quality':>9}{'p50 s':>7}  tiers")
    for s, v in summary.items():
        print(f"{s:<14}{v['cost']:>9.4f}{v['quality']:>9.1%}{v['p50_ms']/1000:>7.2f}  {v['tiers']}"
              + (f"  judged {v['judged']} explored {v['explored']} final T {v['final_T']}" if v["final_T"] else ""))
    print(f"-> {SIM_DIR / (stem + '.csv')}  (plot: uv run --group plot python plot_curves.py {stem})")


if __name__ == "__main__":
    main()
