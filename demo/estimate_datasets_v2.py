"""Cost ESTIMATE for running the datasets-v2 DEV items (data/dev_v2.jsonl). No model is called; $0.

    uv run --group data python estimate_datasets_v2.py          # writes data/estimate.datasets_v2.{json,md}

Prices: ONLY config.json (generic_matrix.models; Opus judge = models.large, as in opus_judge.py). A model without a
price is reported as MISSING, never guessed.

Input tokens  = MEASURED per model: a linear fit of Bedrock's recorded inputTokens on prompt characters over the
                360 v1 dev answers of the same model (data/generic/<cell>.dev.json), applied to each v2 prompt.
Output tokens = ASSUMPTION built from measured numbers (labelled per type below):
                base length for Sonnet 5.5 medium x the model's MEASURED verbosity ratio vs Sonnet medium on the
                closest v1 slice. Worst case = every answer at the cell's max_tokens cap.
Judge         = Opus 5.5 PASS/FAIL, generic per-type rubric (RUBRICS_V2), only where the metric needs a judge
                (summarization, translation, multi_turn; plus math answers the local exact match fails, assumed
                MATH_JUDGE_SHARE). Judge input = same fit on (overhead + rubric + prompt + reference + answer) chars;
                judge output = MEASURED Opus-judge mean on the closest v1 slice (data/generic/opus_judge/).
"""
from __future__ import annotations

import json
import pathlib
import statistics as st
import sys

import evalsets

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
GEN = ROOT / "data" / "generic"
sys.path.insert(0, str(ROOT / "data"))
import build_datasets_v2 as b2  # noqa: E402

MODELS = {m["key"]: m for m in CFG["generic_matrix"]["models"]}
CAP = CFG["generic_matrix"]["max_tokens_by_level"]
JUDGE = {"in": CFG["models"]["large"]["in"], "out": CFG["models"]["large"]["out"], "max_tokens": 1200}
JUDGE_OVERHEAD_CHARS = 330
MATH_JUDGE_SHARE = 0.3   # ASSUMPTION: share of math answers that fail exact match and go to the judge

# cells: name -> list of (type -> (model key, level)); "always" cells use one model for every type.
ALWAYS = {"always Opus 5.5 medium (reference)": ("opus-5.5", "medium"),
          "always Sonnet 5.5 medium (baseline)": ("sonnet-5.5", "medium"),
          "always GPT-6 Luna none (cheap)": ("gpt-6-luna", "none"),
          "always Haiku 4.5 off": ("haiku-4.5", "off")}
# Router = decided config a (per-type, OOS -> Luna 6). The new types have no router class: ASSUMED Decider mapping
# (not measured; a $0 local Decider pass on dev_v2 replaces it): math/code -> reasoning, long_doc_qa/summarization/
# translation -> extraction, multi_turn -> faq.
ROUTER_V1 = {"faq": ("sonnet-5.5", "low"), "extraction": ("sonnet-5.5", "high"), "reasoning": ("gpt-6-luna", "none"),
             "out_of_scope": ("gpt-6-luna", "none")}
ASSUMED_CLASS = {"math_hard": "reasoning", "code": "reasoning", "long_doc_qa": "extraction",
                 "summarization": "extraction", "translation": "extraction", "multi_turn": "faq"}
ANALOGUE = {"math_hard": "reasoning", "code": "extraction", "long_doc_qa": "reasoning", "multi_turn": "faq",
            "summarization": "extraction", "translation": "extraction"}
JUDGED = {"summarization", "translation", "multi_turn", "math_hard"}


def cell_rows(key, lv):
    p = GEN / f"{key}.{lv}.dev.json"
    return json.loads(p.read_text()) if p.exists() else None


V1 = {r["id"]: r for r in evalsets.load("dev")}


def fit_in(key, lv):
    """inputTokens = a + b * prompt_chars, least squares over the 360 v1 dev answers of this cell."""
    d = cell_rows(key, lv)
    xs = [len(V1[i]["prompt"]) for i in d]
    ys = [v["in"] for v in d.values()]
    mx, my = st.mean(xs), st.mean(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b


def mean_out(key, lv, slice_):
    d = cell_rows(key, lv)
    return st.mean(v["out"] for i, v in d.items() if V1[i]["slice"] == slice_)


def opus_judge_out(slice_):
    vals = []
    for f in (GEN / "opus_judge").glob("*.json"):
        for i, v in json.loads(f.read_text()).items():
            if V1[i]["slice"] == slice_ and v.get("judge_output_tokens") is not None:
                vals.append(v["judge_output_tokens"])
    return st.mean(vals)


def base_out_sonnet(r, a_b):
    """ASSUMED visible+thinking output tokens of Sonnet 5.5 medium for one v2 item (see module docstring)."""
    a, b = a_b
    ref_tok = len(r["expected"]) * b
    s = r["slice"]
    if s == "math_hard":       # GSM8K measured out x (MATH L5 / GSM8K official-solution length ratio)
        return mean_out("sonnet-5.5", "medium", "reasoning") * MATH_GSM_RATIO
    if s == "code":            # reference code x2 (code + short explanation) + 60
        return 2 * ref_tok + 60
    if s == "long_doc_qa":     # short justification + letter: GSM8K-like length
        return mean_out("sonnet-5.5", "medium", "reasoning")
    if s == "multi_turn":      # chat reply: measured Sonnet faq length
        return mean_out("sonnet-5.5", "medium", "faq")
    if s == "summarization":   # one paragraph ~ 1.2 x reference summary
        return 1.2 * ref_tok
    if s == "translation":     # Italian reference length
        return 1.05 * ref_tok
    raise KeyError(s)


def math_gsm_ratio():
    import pyarrow.parquet as pq
    gsm = pq.read_table(next((ROOT / "data/.cache/openai__gsm8k").glob("*/main/train-*.parquet"))).to_pylist()
    g = st.mean(len(gsm[int(V1[i]["source_id"].split(":")[1])]["answer"]) for i in V1 if V1[i]["source"] == "gsm8k")
    sols = {}
    for t in b2.MATH_TYPES:
        for k, r in enumerate(b2.read_parquet(f"math_{t}_train.parquet")):
            sols[f"{t}:train:{k}"] = r["solution"]
    m = st.mean(len(sols[r["source_id"]]) for r in evalsets.load("dev_v2") if r["slice"] == "math_hard")
    return m / g, round(m), round(g)


MATH_GSM_RATIO, _M_CH, _G_CH = math_gsm_ratio()


def subsample(rows, per_type):
    """Seeded minimal variant: the first `per_type` items of each type in a fixed shuffled order (same items for
    every cell, so paired comparisons stay paired)."""
    import random
    out = []
    for s in b2.SIZES:
        rs = sorted((r for r in rows if r["slice"] == s), key=lambda r: r["id"])
        random.Random(f"{b2.SEED}:minimal:{s}").shuffle(rs)
        out += rs[:per_type]
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-type", type=int, default=0, help="minimal variant: N seeded items per type (0 = all dev)")
    ap.add_argument("--cells", nargs="*", default=None, help="substring filter on cell names")
    args = ap.parse_args()
    rows = evalsets.load("dev_v2")
    if args.per_type:
        rows = subsample(rows, args.per_type)
    missing = [k for k in {*[v[0] for v in ALWAYS.values()], *[v[0] for v in ROUTER_V1.values()]}
               if not isinstance(MODELS.get(k, {}).get("in"), (int, float))]
    fits = {}
    needed = {*ALWAYS.values(), *ROUTER_V1.values()}
    for k, lv in needed:
        fits[(k, lv)] = fit_in(k, lv)
    sonnet_fit = fits[("sonnet-5.5", "medium")]
    opus_fit = fits[("opus-5.5", "medium")]
    verb = {(k, lv, s): mean_out(k, lv, s) / mean_out("sonnet-5.5", "medium", s)
            for k, lv in needed for s in set(ANALOGUE.values())}
    jout = {s: opus_judge_out(ANALOGUE[s] if s != "multi_turn" else "faq") for s in b2.SIZES}
    jout["math_hard"] = opus_judge_out("reasoning")

    cells = {name: {s: kl for s in b2.SIZES} for name, kl in ALWAYS.items()}
    cells["router (config a, ASSUMED class mapping)"] = {s: ROUTER_V1[ASSUMED_CLASS[s]] for s in b2.SIZES}
    if args.cells:
        cells = {k: v for k, v in cells.items() if any(c.lower() in k.lower() for c in args.cells)}
    nt = {s: sum(r["slice"] == s for r in rows) for s in b2.SIZES}

    out = {"prices_per_1M": {k: [MODELS[k]["in"], MODELS[k]["out"]] for k, _ in needed},
           "opus_judge_price_per_1M": [JUDGE["in"], JUDGE["out"]], "missing_prices": missing,
           "math_vs_gsm8k_solution_chars": [_M_CH, _G_CH, round(MATH_GSM_RATIO, 2)], "cells": {}}
    for name, plan in cells.items():
        per = {}
        for s in b2.SIZES:
            k, lv = plan[s]
            m = MODELS[k]
            a, b = fits[(k, lv)]
            rs = [r for r in rows if r["slice"] == s]
            ans_typ = ans_worst = j_typ = j_worst = 0.0
            tin = tout = 0
            for r in rs:
                ti = a + b * len(r["prompt"])
                to = base_out_sonnet(r, sonnet_fit) * verb[(k, lv, ANALOGUE[s])]
                tin += ti
                tout += to
                ans_typ += (ti * m["in"] + to * m["out"]) / 1e6
                ans_worst += (ti * m["in"] + CAP[lv] * m["out"]) / 1e6
                if s in JUDGED:
                    share = MATH_JUDGE_SHARE if s == "math_hard" else 1.0
                    ja, jb = opus_fit
                    ans_chars = to / sonnet_fit[1]
                    rub = len(b2.RUBRICS_V2[r["rubric"] or "math_equiv"])
                    jin_typ = ja + jb * (JUDGE_OVERHEAD_CHARS + rub + len(r["prompt"]) + len(r["expected"]) + 60 + ans_chars)
                    jin_w = ja + jb * (JUDGE_OVERHEAD_CHARS + rub + len(r["prompt"]) + len(r["expected"]) + 60 + CAP[lv] / jb)
                    j_typ += share * (jin_typ * JUDGE["in"] + jout[s] * JUDGE["out"]) / 1e6
                    j_worst += (jin_w * JUDGE["in"] + JUDGE["max_tokens"] * JUDGE["out"]) / 1e6
            per[s] = {"model": f"{k}:{lv}", "n": len(rs), "in_tok_mean": round(tin / len(rs)),
                      "out_tok_mean": round(tout / len(rs)), "answers_usd": round(ans_typ, 3),
                      "answers_worst_usd": round(ans_worst, 3), "opus_judge_usd": round(j_typ, 3),
                      "opus_judge_worst_usd": round(j_worst, 3)}
        tot = {k2: round(sum(v[k2] for v in per.values()), 3) for k2 in
               ("answers_usd", "answers_worst_usd", "opus_judge_usd", "opus_judge_worst_usd")}
        out["cells"][name] = {"per_type": per, "total": tot}
    tag = f".n{args.per_type}" if args.per_type else ""
    tag += ".subset" if args.cells else ""
    (ROOT / "data" / f"estimate.datasets_v2{tag}.json").write_text(json.dumps(out, indent=1) + "\n")

    L = [f"# Datasets v2: dev cost estimate (no calls; `uv run --group data python estimate_datasets_v2.py"
         f"{' --per-type ' + str(args.per_type) if args.per_type else ''}{' --cells ' + ' '.join(repr(c) for c in args.cells) if args.cells else ''}`)", "",
         f"Prices from config.json only. Missing prices: {missing or 'none'}. Opus judge at models.large "
         f"${JUDGE['in']}/${JUDGE['out']} per 1M. MATH L5 official solutions are {MATH_GSM_RATIO:.2f}x GSM8K's "
         f"({_M_CH} vs {_G_CH} chars), used to scale math output. Typical = assumptions in the module docstring; "
         "worst = every answer at its max_tokens cap and every verdict at 1,200 tokens.", ""]
    types = list(b2.SIZES)
    L.append("| cell | " + " | ".join(f"{t} (n={nt[t]})" for t in types) + " | answers $ | Opus judge $ | total $ | worst $ |")
    L.append("|---" * (len(types) + 5) + "|")
    for name, c in out["cells"].items():
        p = c["per_type"]
        cellv = [f"{p[t]['answers_usd'] + p[t]['opus_judge_usd']:.2f}" for t in types]
        t = c["total"]
        L.append(f"| {name} | " + " | ".join(cellv) + f" | {t['answers_usd']:.2f} | {t['opus_judge_usd']:.2f} | "
                 f"{t['answers_usd'] + t['opus_judge_usd']:.2f} | {t['answers_worst_usd'] + t['opus_judge_worst_usd']:.2f} |")
    L += ["", "Per-type cells = answers + Opus judge for that cell. Judge only on summarization, translation, "
          f"multi_turn and {int(MATH_JUDGE_SHARE * 100)}% of math (local metrics elsewhere).", "",
          "Mean tokens per item (input fit / assumed output):", ""]
    L.append("| cell | " + " | ".join(types) + " |")
    L.append("|---" * (len(types) + 1) + "|")
    for name, c in out["cells"].items():
        L.append(f"| {name} | " + " | ".join(f"{c['per_type'][t]['in_tok_mean']} / {c['per_type'][t]['out_tok_mean']}"
                                             for t in types) + " |")
    (ROOT / "data" / f"estimate.datasets_v2{tag}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
