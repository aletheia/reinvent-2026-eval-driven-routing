"""$0 cost / latency projection for an eval-driven cascade (Haiku 4.5 -> Sonnet 5.5 -> Opus 5.5) on ARC.

DESIGN ONLY (docs/DESIGN-eval-driven-cascade.md). No Bedrock / AWS call: stdlib only, never imports models.py
or boto3. Every input is read from committed repo data:

  * ARC measured answers, Sonnet 5.5 medium and Opus 5.5 medium: data/arc/{dev_arc,heldout_arc}/{sonnet,opus}.json
  * Haiku 4.5 (thinking off) has NO ARC data. Its ARC tokens / latency are ESTIMATED as
    Sonnet-on-ARC x (Haiku / Sonnet ratio on the plan D dev matrix 'reasoning' slice, same 80 items, same generic
    prompt): data/generic/haiku-4.5.off.dev.json vs data/generic/sonnet-5.5.medium.dev.json. 'reasoning' is the
    analogue arc_run.py already uses for ARC (short question, short answer).
  * Prices: config.json (generic_matrix.models for Haiku 4.5 / Sonnet 5.5, frozen router cells for Opus 5.5,
    cross_family_check for the DeepSeek V3.2 check, small_candidates for GPT-6 Luna).
  * Check (judge) tokens: input = the ARC prompt (Sonnet-measured input tokens) + the answer being checked +
    CHECK_PREAMBLE_TOKENS (ASSUMPTION); output = cross_family_check.est_output_tokens (66, itself an assumption in
    config.json); worst case = its max_tokens cap.
  * Escalation rates are SCENARIOS (assumptions), not measurements; the 19.52% expected handoff rate is the share
    Kiro reports on DeepSWE v1.1 (https://kiro.dev/blog/model-cascade/), a different benchmark.

    python3 cascade_estimate.py            # writes data/estimate.cascade_arc.{json,md}
"""
from __future__ import annotations

import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
CFG = json.loads((ROOT / "config.json").read_text())
OUT_JSON = DATA / "estimate.cascade_arc.json"
OUT_MD = DATA / "estimate.cascade_arc.md"

N_DEV, N_HELDOUT = 40, 300
WARMUP_N = 10                 # same discarded warmups per arm as generic_matrix / arc_run
CHECK_PREAMBLE_TOKENS = 100   # ASSUMPTION: generic check instructions on top of question + answer
ANALOGUE_SLICE = "reasoning"
# escalation scenarios (ASSUMPTIONS): e1 = share of items Haiku -> Sonnet, e2 = share of escalated items Sonnet -> Opus
SCENARIOS = {
    "low": {"tokens": "p25", "e1": 0.05, "e2": 0.0},
    "expected": {"tokens": "mean", "e1": 0.1952, "e2": 0.25},
    "high": {"tokens": "p95", "e1": 0.40, "e2": 0.50},
}
SENSITIVITY_E1 = [0.0, 0.05, 0.10, 0.1952, 0.30, 0.40, 0.60, 1.0]


def pct(xs, p):
    xs = sorted(xs)
    i = (len(xs) - 1) * p
    lo = int(i)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def stat(xs, which):
    return {"p25": pct(xs, 0.25), "mean": st.mean(xs), "p50": pct(xs, 0.5), "p95": pct(xs, 0.95)}[which]


def gm_model(key):
    return next(m for m in CFG["generic_matrix"]["models"] if m["key"] == key)


def prices():
    fz = json.loads((DATA / "generic" / "heldout_v2.headline.frozen.json").read_text())["router"]["cells"]
    luna = next(m for m in CFG["small_candidates"]["models"] if m["key"] == "gpt-6-luna")
    cf = CFG["cross_family_check"]
    return {
        "haiku": (gm_model("haiku-4.5")["in"], gm_model("haiku-4.5")["out"]),
        "sonnet": tuple(fz["sonnet-5.5:medium"]["price_in_out_per_1M"]),
        "opus": tuple(fz["opus-5.5:medium"]["price_in_out_per_1M"]),
        "check_deepseek": (cf["in"], cf["out"]),
        "check_gpt6luna": (luna["in"], luna["out"]),
    }


def usd(p, tin, tout):
    return (tin * p[0] + tout * p[1]) / 1e6


def arc_records():
    recs = {}
    for s in ("dev_arc", "heldout_arc"):
        for arm in ("sonnet", "opus"):
            recs[(s, arm)] = list(json.loads((DATA / "arc" / s / f"{arm}.json").read_text()).values())
    return recs


def haiku_ratios():
    g = DATA / "generic"
    h = json.loads((g / "haiku-4.5.off.dev.json").read_text())
    s = json.loads((g / "sonnet-5.5.medium.dev.json").read_text())
    ks = [k for k in s if s[k].get("slice") == ANALOGUE_SLICE and k in h]
    return {
        "n_items": len(ks),
        "in_ratio": sum(h[k]["in"] for k in ks) / sum(s[k]["in"] for k in ks),
        "out_ratio": sum(h[k]["out"] for k in ks) / sum(s[k]["out"] for k in ks),
        "latency_p50_ratio": st.median(h[k]["latency_ms"] for k in ks) / st.median(s[k]["latency_ms"] for k in ks),
        "pass_haiku": sum(bool(h[k]["pass"]) for k in ks),
        "pass_sonnet": sum(bool(s[k]["pass"]) for k in ks),
        "source": "data/generic/haiku-4.5.off.dev.json vs sonnet-5.5.medium.dev.json, slice 'reasoning'",
    }


def build():
    P = prices()
    R = arc_records()
    hr = haiku_ratios()
    pool = R[("dev_arc", "sonnet")] + R[("heldout_arc", "sonnet")]
    pool_o = R[("dev_arc", "opus")] + R[("heldout_arc", "opus")]
    s_in = [r["in"] for r in pool]
    s_out = [r["out"] for r in pool]
    o_out = [r["out"] for r in pool_o]
    check_out = CFG["cross_family_check"]["est_output_tokens"]
    check_cap = CFG["cross_family_check"]["max_tokens"]

    measured = {}
    for (s, arm), rows in R.items():
        measured[f"{s}/{arm}"] = {
            "n": len(rows), "pass": sum(bool(r["pass"]) for r in rows),
            "usd_sum": round(sum(r["cost_usd"] for r in rows), 6),
            "usd_per_answer": round(st.mean(r["cost_usd"] for r in rows), 6),
            "in_mean": round(st.mean(r["in"] for r in rows), 1),
            "out_mean": round(st.mean(r["out"] for r in rows), 1),
            "latency_p50_ms": round(pct([r["latency_ms"] for r in rows], 0.5)),
            "latency_p95_ms": round(pct([r["latency_ms"] for r in rows], 0.95)),
        }

    def per_call(which):
        tin_s, tout_s, tout_o = stat(s_in, which), stat(s_out, which), stat(o_out, which)
        tin_h, tout_h = tin_s * hr["in_ratio"], tout_s * hr["out_ratio"]
        c = {
            "haiku": usd(P["haiku"], tin_h, tout_h),
            "sonnet": usd(P["sonnet"], tin_s, tout_s),
            "opus": usd(P["opus"], tin_s, tout_o),
            # check input = question (Sonnet-measured prompt tokens) + checked answer + preamble
            "check_on_haiku": usd(P["check_deepseek"], tin_s + tout_h + CHECK_PREAMBLE_TOKENS, check_out),
            "check_on_sonnet": usd(P["check_deepseek"], tin_s + tout_s + CHECK_PREAMBLE_TOKENS, check_out),
            "check_on_haiku_gpt6luna": usd(P["check_gpt6luna"], tin_s + tout_h + CHECK_PREAMBLE_TOKENS, check_out),
        }
        tok = {"sonnet_in": tin_s, "sonnet_out": tout_s, "opus_out": tout_o, "haiku_in_est": tin_h,
               "haiku_out_est": tout_h, "check_out_assumed": check_out}
        return c, tok

    def item_cost(c, e1, e2, check="check_on_haiku"):
        return c["haiku"] + c[check] + e1 * (c["sonnet"] + c["check_on_sonnet"]) + e1 * e2 * c["opus"]

    scen = {}
    for name, sc in SCENARIOS.items():
        c, tok = per_call(sc["tokens"])
        held = N_HELDOUT * item_cost(c, sc["e1"], sc["e2"])
        # dev: Haiku + check on all 40, check on the EXISTING dev Sonnet answers (for the Sonnet->Opus threshold);
        # dev Sonnet / Opus answers are reused (dev only), so no new Sonnet / Opus calls on dev.
        dev = N_DEV * (c["haiku"] + c["check_on_haiku"] + c["check_on_sonnet"])
        warm = WARMUP_N * c["haiku"]
        scen[name] = {
            "assumptions": sc, "per_call_usd": {k: round(v, 7) for k, v in c.items()},
            "tokens": {k: round(v, 1) for k, v in tok.items()},
            "per_item_heldout_usd": round(item_cost(c, sc["e1"], sc["e2"]), 7),
            "per_item_heldout_usd_gpt6luna_check": round(item_cost(c, sc["e1"], sc["e2"], "check_on_haiku_gpt6luna"), 7),
            "dev_usd": round(dev, 4), "warmup_usd": round(warm, 4), "heldout_usd": round(held, 4),
            "total_usd": round(dev + warm + held, 4),
            "check_overhead_share_heldout": round(
                N_HELDOUT * (c["check_on_haiku"] + sc["e1"] * c["check_on_sonnet"]) / held, 3),
        }

    c_mean, _ = per_call("mean")
    sens = [{"e1": e1, "e2": 0.25, "per_item_usd": round(item_cost(c_mean, e1, 0.25), 7),
             "vs_always_sonnet_measured": round(item_cost(c_mean, e1, 0.25) / measured["heldout_arc/sonnet"]["usd_per_answer"], 3),
             "vs_always_opus_measured": round(item_cost(c_mean, e1, 0.25) / measured["heldout_arc/opus"]["usd_per_answer"], 3)}
            for e1 in SENSITIVITY_E1]
    # break-even: cascade per item == always-Sonnet measured per answer (e2 = 0.25)
    s_meas = measured["heldout_arc/sonnet"]["usd_per_answer"]
    base = c_mean["haiku"] + c_mean["check_on_haiku"]
    step = c_mean["sonnet"] + c_mean["check_on_sonnet"] + 0.25 * c_mean["opus"]
    breakeven_e1 = (s_meas - base) / step

    # worst case: every answer at its cap, every item escalates to Opus
    caps = {"haiku": CFG["generic_matrix"]["max_tokens_by_level"]["off"],
            "sonnet": 6000, "opus": 6000, "check": check_cap}
    tin_max = max(s_in)
    worst_item = (usd(P["haiku"], tin_max, caps["haiku"]) + usd(P["check_deepseek"], tin_max + caps["haiku"] + CHECK_PREAMBLE_TOKENS, caps["check"])
                  + usd(P["sonnet"], tin_max, caps["sonnet"]) + usd(P["check_deepseek"], tin_max + caps["sonnet"] + CHECK_PREAMBLE_TOKENS, caps["check"])
                  + usd(P["opus"], tin_max, caps["opus"]))
    worst = (N_HELDOUT + N_DEV) * worst_item + WARMUP_N * usd(P["haiku"], tin_max, caps["haiku"])

    # latency (ms): Haiku ESTIMATED = Sonnet ARC p50 x ratio; check latency UNMEASURED -> placeholder = Haiku est
    s_p50 = pct([r["latency_ms"] for r in pool], 0.5)
    o_p50 = pct([r["latency_ms"] for r in pool_o], 0.5)
    h_p50 = s_p50 * hr["latency_p50_ratio"]
    lat = {}
    for name, sc in SCENARIOS.items():
        e1, e2 = sc["e1"], sc["e2"]
        lj = h_p50
        no_esc = h_p50 + lj
        one = no_esc + s_p50 + lj
        two = one + o_p50
        lat[name] = {"no_escalation_ms": round(no_esc), "escalated_to_sonnet_ms": round(one),
                     "escalated_to_opus_ms": round(two),
                     "expected_ms": round((1 - e1) * no_esc + e1 * (1 - e2) * one + e1 * e2 * two)}

    # variants (expected tokens): two-tier Sonnet -> Opus with the same check; structural-only check (free) on Haiku
    variants = {}
    for e in (0.0, 0.05, 0.1952, 0.40):
        two = c_mean["sonnet"] + c_mean["check_on_sonnet"] + e * c_mean["opus"]
        hs = c_mean["haiku"] + e * c_mean["sonnet"]
        variants[f"e={e}"] = {
            "two_tier_sonnet_to_opus_per_item_usd": round(two, 7),
            "two_tier_heldout_usd": round(N_HELDOUT * two, 4),
            "two_tier_vs_always_opus_measured": round(two / measured["heldout_arc/opus"]["usd_per_answer"], 3),
            "structural_only_haiku_to_sonnet_per_item_usd": round(hs, 7),
            "structural_only_vs_always_sonnet_measured": round(hs / s_meas, 3),
            "gpt6luna_check_three_tier_per_item_usd": round(item_cost(c_mean, e, 0.25, "check_on_haiku_gpt6luna"), 7),
        }

    return {
        "variants_expected_tokens": variants,
        "_label": "ESTIMATE ($0, no Bedrock call). Cascade Haiku 4.5 (off) -> Sonnet 5.5 medium -> Opus 5.5 medium "
                  "on ARC dev 40 + held-out 300, with an independent DeepSeek V3.2 check. Haiku and check figures are "
                  "ESTIMATES; escalation rates are ASSUMED scenarios.",
        "prices_per_1M": P, "haiku_ratio_source": hr, "measured_arc": measured,
        "check_preamble_tokens_assumption": CHECK_PREAMBLE_TOKENS, "warmup_n": WARMUP_N,
        "scenarios": scen, "sensitivity_e1_expected_tokens": sens,
        "breakeven_e1_vs_always_sonnet": round(breakeven_e1, 4),
        "worst_case_all_caps_all_escalate_usd": round(worst, 2),
        "latency_estimate": {"sonnet_arc_p50_ms": round(s_p50), "opus_arc_p50_ms": round(o_p50),
                             "haiku_p50_est_ms": round(h_p50),
                             "check_latency_ms": "UNMEASURED; placeholder = Haiku estimate", "by_scenario": lat},
    }


def md(e):
    L = ["# ARC cascade projection (estimate, $0, no Bedrock call)", "", e["_label"], "",
         "| scenario | tokens | e1 (H->S) | e2 (S->O given escalated) | dev USD | warmup USD | held-out USD | total USD | check share of held-out |",
         "|---|---|---|---|---|---|---|---|---|"]
    for n, s in e["scenarios"].items():
        a = s["assumptions"]
        L.append(f"| {n} | {a['tokens']} | {a['e1']:.2%} | {a['e2']:.0%} | {s['dev_usd']:.4f} | {s['warmup_usd']:.4f} | "
                 f"{s['heldout_usd']:.4f} | {s['total_usd']:.4f} | {s['check_overhead_share_heldout']:.0%} |")
    L += ["", f"Worst case (every call at its cap, every item escalates to Opus): ${e['worst_case_all_caps_all_escalate_usd']}",
          f"Break-even e1 vs measured always-Sonnet per answer (mean tokens, e2 = 25%): {e['breakeven_e1_vs_always_sonnet']:.1%}", ""]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    est = build()
    OUT_JSON.write_text(json.dumps(est, indent=1) + "\n")
    OUT_MD.write_text(md(est))
    print(json.dumps({k: est[k] for k in ("scenarios", "sensitivity_e1_expected_tokens", "breakeven_e1_vs_always_sonnet",
                                          "worst_case_all_caps_all_escalate_usd", "latency_estimate", "haiku_ratio_source",
                                          "measured_arc")}, indent=1))
