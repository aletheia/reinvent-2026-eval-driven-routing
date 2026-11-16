"""Build BENCHMARK.md and docs/benchmark/*.png from held-out result JSONs.

$0: no Bedrock calls. Reads already-written analyse outputs only.

    uv run --project demo --group plot python demo/benchmark_report.py

Sources:
  demo/data/summary/arc.result.arc_v2.08c4744.json   (feat/arc-dataset @08c4744)
  demo/data/<ds>/heldout_<ds>.result.json            (feat/more-datasets)
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_MD = ROOT / "BENCHMARK.md"
OUT_DIR = ROOT / "docs" / "benchmark"

# Display order matches RESULTS-more-datasets.md.
ROWS = [
    ("arc", "ARC", "ARC (Easy+Challenge)", HERE / "data/summary/arc.result.arc_v2.08c4744.json"),
    ("squad", "SQuAD 2.0", "SQuAD 2.0", HERE / "data/squad/heldout_squad.result.json"),
    ("ifeval", "IFEval", "IFEval", HERE / "data/ifeval/heldout_ifeval.result.json"),
    ("bcb", "BigCodeBench", "BigCodeBench (instruct, v0.1.4)", HERE / "data/bcb/heldout_bcb.result.json"),
    ("mmlupro", "MMLU-Pro", "MMLU-Pro", HERE / "data/mmlupro/heldout_mmlupro.result.json"),
    ("bbh", "BBH", "BIG-Bench Hard", HERE / "data/bbh/heldout_bbh.result.json"),
    ("drop", "DROP", "DROP", HERE / "data/drop/heldout_drop.result.json"),
    ("clinc", "CLINC150", "CLINC150 (plus)", HERE / "data/clinc/heldout_clinc.result.json"),
    ("banking77", "Banking77", "Banking77", HERE / "data/banking77/heldout_banking77.result.json"),
]

ARMS = ("luna", "sonnet", "opus", "routed")
ARM_LABEL = {"luna": "Luna", "sonnet": "Sonnet", "opus": "Opus", "routed": "Routed"}
# Colour-blind-safe-ish qualitative palette (Okabe–Ito-inspired).
ARM_COLOR = {
    "luna": "#009E73",
    "sonnet": "#0072B2",
    "opus": "#000000",
    "routed": "#E69F00",
}
GOOD = "#009E73"   # cheaper / faster / more accurate
BAD = "#D55E00"    # pricier / slower / less accurate
NEUTRAL = "#7A7A7A"
INK = "#1A1A1A"
GRID = "#D9D9D9"
WIN_FILL = "#C8E6D0"
TIE_FILL = "#EEEEEE"
LOSS_FILL = "#F5D0C5"

MINUS = "\u2212"  # typographic minus


def minusify(s: str) -> str:
    return s.replace("-", MINUS)


def pp(x: float) -> str:
    return minusify(f"{x:+.2f}")


def pct1(x: float) -> str:
    return minusify(f"{x:+.1f}%")


def ci_pp(lo: float, hi: float) -> str:
    return f"[{pp(lo)}, {pp(hi)}]"


def ci_pct(lo: float, hi: float) -> str:
    return f"[{pct1(lo)}, {pct1(hi)}]"


def rate(x: float) -> str:
    return f"{100 * x:.1f}%"


def usd(x: float) -> str:
    if x < 0.1:
        return f"${x:.4f}"
    return f"${x:.2f}"


def sec(ms: float) -> str:
    s = ms / 1000.0
    if s < 10:
        return f"{s:.2f} s"
    return f"{s:.1f} s"


def call_acc(lo: float, hi: float) -> str:
    if lo > 0:
        return "better"
    if hi < 0:
        return "worse"
    return "as good"


def call_cost(lo: float, hi: float) -> str:
    if hi < 0:
        return "cheaper"
    if lo > 0:
        return "pricier"
    return "similar cost"


def call_lat(lo: float, hi: float) -> str:
    if hi < 0:
        return "faster"
    if lo > 0:
        return "slower"
    return "similar"


def score(call: str) -> str:
    if call in {"better", "cheaper", "faster"}:
        return "win"
    if call in {"worse", "pricier", "slower"}:
        return "loss"
    return "tie"


def verdict(cost: str, acc: str) -> str:
    return f"{cost}, {acc}"


def n_opus(cells: dict) -> int:
    return sum(v for k, v in cells.items() if k.startswith("opus"))


def load_row(key: str, short: str, label: str, path: Path) -> dict:
    j = json.loads(path.read_text())
    arms = j["arms"]
    paired = j["paired"]
    cells = arms["routed"]["cells"]
    to_opus = n_opus(cells)
    row = {
        "key": key,
        "short": short,
        "label": label,
        "path": path,
        "n": j["n"],
        "n_items_total": j.get("n_items_total", j["n"]),
        "router_config_sha256": j["router_config_sha256"],
        "to_opus": to_opus,
        "to_opus_share": to_opus / j["n"],
        "arms": {},
        "vs": {},
    }
    for a in ARMS:
        arm = arms[a]
        row["arms"][a] = {
            "pass": arm["pass"],
            "pass_rate": arm["pass_rate"],
            "wilson95": arm["wilson95"],
            "answers_usd": arm["answers_usd"],
            "p50_ms": arm["p50_ms"],
            "p95_ms": arm["p95_ms"],
            "cells": arm["cells"],
        }
    for baseline in ("sonnet", "opus"):
        p = paired[f"routed_vs_{baseline}"]
        ci = p["ci95"]
        row["vs"][baseline] = {
            "dquality_pp": p["dquality_pp"],
            "dquality_pp_lo": ci["dquality_pp"]["lo95"],
            "dquality_pp_hi": ci["dquality_pp"]["hi95"],
            "dcost_pct": p["dcost_pct"],
            "dcost_lo": ci["dcost_pct"]["lo95"],
            "dcost_hi": ci["dcost_pct"]["hi95"],
            "dp50_pct": p["dp50_pct"],
            "dp50_lo": ci["dp50_pct"]["lo95"],
            "dp50_hi": ci["dp50_pct"]["hi95"],
            "dp95_pct": p["dp95_pct"],
            "dp95_lo": ci["dp95_pct"]["lo95"],
            "dp95_hi": ci["dp95_pct"]["hi95"],
        }
        v = row["vs"][baseline]
        v["acc_call"] = call_acc(v["dquality_pp_lo"], v["dquality_pp_hi"])
        v["cost_call"] = call_cost(v["dcost_lo"], v["dcost_hi"])
        v["lat_call"] = call_lat(v["dp50_lo"], v["dp50_hi"])  # median is the latency dimension
        v["lat_p95_call"] = call_lat(v["dp95_lo"], v["dp95_hi"])
        v["acc_score"] = score(v["acc_call"])
        v["cost_score"] = score(v["cost_call"])
        v["lat_score"] = score(v["lat_call"])
        v["verdict"] = verdict(v["cost_call"], v["acc_call"])
    return row


def load_all() -> list[dict]:
    rows = []
    for key, short, label, path in ROWS:
        if not path.exists():
            raise FileNotFoundError(path)
        rows.append(load_row(key, short, label, path))
    return rows


def aggregates(rows: list[dict]) -> dict:
    tot_usd = {a: sum(r["arms"][a]["answers_usd"] for r in rows) for a in ARMS}
    mean_pr = {a: sum(r["arms"][a]["pass_rate"] for r in rows) / len(rows) for a in ARMS}
    tot_pass = {a: sum(r["arms"][a]["pass"] for r in rows) for a in ARMS}
    tot_n = sum(r["n"] for r in rows)
    return {"usd": tot_usd, "mean_pr": mean_pr, "pass": tot_pass, "n": tot_n, "n_datasets": len(rows)}


def count_scores(rows: list[dict], baseline: str, dim: str) -> dict[str, int]:
    key = {"accuracy": "acc_score", "cost": "cost_score", "latency": "lat_score"}[dim]
    out = {"win": 0, "tie": 0, "loss": 0}
    for r in rows:
        out[r["vs"][baseline][key]] += 1
    return out


def style_rc() -> None:
    plt.rcParams.update({
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": INK,
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "text.color": INK,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "figure.dpi": 140,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
    })


def _bar_color(value: float, good_when_negative: bool) -> str:
    if abs(value) < 1e-12:
        return NEUTRAL
    good = value < 0 if good_when_negative else value > 0
    return GOOD if good else BAD


def plot_delta_panels(rows: list[dict], field: str, lo: str, hi: str, xlabel: str,
                      path: Path, good_when_negative: bool, fmt) -> None:
    """Two-panel horizontal bars with 95% CI, vs Sonnet | vs Opus."""
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.4), sharey=True)
    labels = [r["short"] for r in rows][::-1]
    y = list(range(len(rows)))
    for ax, baseline, title in (
        (axes[0], "sonnet", "Routed vs Sonnet"),
        (axes[1], "opus", "Routed vs Opus"),
    ):
        vals = [r["vs"][baseline][field] for r in rows][::-1]
        los = [r["vs"][baseline][lo] for r in rows][::-1]
        his = [r["vs"][baseline][hi] for r in rows][::-1]
        colors = [_bar_color(v, good_when_negative) for v in vals]
        xerr = [[v - l for v, l in zip(vals, los)], [h - v for v, h in zip(vals, his)]]
        ax.barh(y, vals, color=colors, height=0.66, zorder=3)
        ax.errorbar(vals, y, xerr=xerr, fmt="none", ecolor=INK, elinewidth=0.9,
                    capsize=2.4, capthick=0.9, zorder=4)
        ax.axvline(0, color=INK, lw=0.8, zorder=2)
        ax.set_yticks(y, labels)
        ax.set_xlabel(xlabel)
        ax.set_title(title)
        ax.grid(axis="x", zorder=0)
        # light value labels just beyond the CI
        for yi, v, l, h in zip(y, vals, los, his):
            edge = h if v >= 0 else l
            ha = "left" if v >= 0 else "right"
            dx = 0.4 if v >= 0 else -0.4
            # dx in data units is awkward across scales; use annotate with offset points
            ax.annotate(fmt(v), (edge, yi), xytext=(6 if v >= 0 else -6, 0),
                        textcoords="offset points", ha=ha, va="center", fontsize=8, color=INK)
        # expand x a bit for labels
        xmin = min(los + [0])
        xmax = max(his + [0])
        pad = 0.18 * (xmax - xmin if xmax != xmin else 1)
        ax.set_xlim(xmin - pad, xmax + pad)
    fig.suptitle(xlabel + "  \u00b7  whiskers are paired-bootstrap 95% CI", fontsize=11, y=1.02)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_latency_panels(rows: list[dict], path: Path) -> None:
    """Grouped horizontal bars: p50 and p95 \u0394% with CI, vs Sonnet | vs Opus."""
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 6.2), sharey=True)
    labels = [r["short"] for r in rows][::-1]
    y = list(range(len(rows)))
    offset = 0.18
    height = 0.32
    series = [
        ("p50 (median)", "dp50_pct", "dp50_lo", "dp50_hi", "#0072B2"),
        ("p95", "dp95_pct", "dp95_lo", "dp95_hi", "#E69F00"),
    ]
    for ax, baseline, title in (
        (axes[0], "sonnet", "Routed vs Sonnet"),
        (axes[1], "opus", "Routed vs Opus"),
    ):
        for i, (name, field, lo, hi, color) in enumerate(series):
            sign = -1 if i == 0 else 1
            ys = [yi + sign * offset for yi in y]
            vals = [r["vs"][baseline][field] for r in rows][::-1]
            los = [r["vs"][baseline][lo] for r in rows][::-1]
            his = [r["vs"][baseline][hi] for r in rows][::-1]
            xerr = [[v - l for v, l in zip(vals, los)], [h - v for v, h in zip(vals, his)]]
            ax.barh(ys, vals, color=color, height=height, zorder=3, label=name)
            ax.errorbar(vals, ys, xerr=xerr, fmt="none", ecolor=INK, elinewidth=0.8,
                        capsize=2.0, capthick=0.8, zorder=4)
        ax.axvline(0, color=INK, lw=0.8, zorder=2)
        ax.set_yticks(y, labels)
        ax.set_xlabel("latency \u0394% (negative = Routed faster)")
        ax.set_title(title)
        ax.grid(axis="x", zorder=0)
        all_lo = [r["vs"][baseline][k] for r in rows for k in ("dp50_lo", "dp95_lo")]
        all_hi = [r["vs"][baseline][k] for r in rows for k in ("dp50_hi", "dp95_hi")]
        xmin, xmax = min(all_lo + [0]), max(all_hi + [0])
        pad = 0.12 * (xmax - xmin if xmax != xmin else 1)
        ax.set_xlim(xmin - pad, xmax + pad)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.01), fontsize=9)
    fig.suptitle("Latency \u0394% for p50 and p95  \u00b7  whiskers are paired-bootstrap 95% CI",
                 fontsize=11, y=1.06)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path)
    plt.close(fig)


def plot_scatter(rows: list[dict], path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.6), sharey=True)
    for ax, baseline, title in (
        (axes[0], "sonnet", "Routed vs Sonnet"),
        (axes[1], "opus", "Routed vs Opus"),
    ):
        xs = [r["vs"][baseline]["dcost_pct"] for r in rows]
        ys = [r["vs"][baseline]["dquality_pp"] for r in rows]
        ax.axvline(0, color=INK, lw=0.8, zorder=1)
        ax.axhline(0, color=INK, lw=0.8, zorder=1)
        # shade the "cheaper and more accurate" quadrant
        ax.axhspan(0, 40, xmin=0, xmax=0, color="none")  # no-op; fill after limits
        ax.scatter(xs, ys, s=64, c=ARM_COLOR["routed"], zorder=3, edgecolors=INK, linewidths=0.4)
        # Manual offsets to keep labels off the dots and off each other.
        offsets = {
            ("sonnet", "ARC"): (-28, -12),
            ("sonnet", "SQuAD 2.0"): (6, 6),
            ("sonnet", "IFEval"): (-8, 10),
            ("sonnet", "BigCodeBench"): (-78, 6),
            ("sonnet", "MMLU-Pro"): (6, -12),
            ("sonnet", "BBH"): (6, -12),
            ("sonnet", "DROP"): (6, -12),
            ("sonnet", "CLINC150"): (6, -12),
            ("sonnet", "Banking77"): (6, -14),
            ("opus", "ARC"): (6, 6),
            ("opus", "SQuAD 2.0"): (6, -14),
            ("opus", "IFEval"): (-40, -14),
            ("opus", "BigCodeBench"): (-78, -12),
            ("opus", "MMLU-Pro"): (6, -12),
            ("opus", "BBH"): (6, -12),
            ("opus", "DROP"): (6, 6),
            ("opus", "CLINC150"): (6, 6),
            ("opus", "Banking77"): (6, 6),
        }
        for r, x, y in zip(rows, xs, ys):
            dx, dy = offsets[(baseline, r["short"])]
            ax.annotate(r["short"], (x, y), textcoords="offset points", xytext=(dx, dy),
                        fontsize=8, color=INK)
        ax.set_xlabel("cost \u0394% (negative = Routed cheaper)")
        ax.set_title(title)
        ax.grid(True, zorder=0)
    axes[0].set_ylabel("accuracy \u0394pp (positive = Routed more accurate)")
    # shade after autoscale
    for ax in axes:
        xmin, xmax = ax.get_xlim()
        ymin, ymax = ax.get_ylim()
        # pad a little
        ax.set_xlim(min(xmin, -5), max(xmax, 5))
        ax.set_ylim(min(ymin, -2), max(ymax, 2))
        xmin, xmax = ax.get_xlim()
        ymin, ymax = ax.get_ylim()
        ax.fill_between([xmin, 0], 0, ymax, color=GOOD, alpha=0.08, zorder=0)
        ax.fill_between([0, xmax], ymin, 0, color=BAD, alpha=0.06, zorder=0)
    fig.suptitle("Accuracy \u0394pp vs cost \u0394%  \u00b7  shaded: cheaper and more accurate (upper left)",
                 fontsize=11, y=1.02)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_pass_rates(rows: list[dict], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(11.2, 5.2))
    n = len(rows)
    x = list(range(n))
    width = 0.18
    offsets = [-1.5, -0.5, 0.5, 1.5]
    for off, arm in zip(offsets, ARMS):
        vals = [100 * r["arms"][arm]["pass_rate"] for r in rows]
        ax.bar([i + off * width for i in x], vals, width=width, color=ARM_COLOR[arm],
               label=ARM_LABEL[arm], zorder=3)
    ax.set_xticks(x, [r["short"] for r in rows], rotation=20, ha="right")
    ax.set_ylabel("pass rate (%)")
    ax.set_ylim(0, 105)
    ax.grid(axis="y", zorder=0)
    ax.set_title("Held-out pass rate by arm")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=4, frameon=False)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.22)
    fig.savefig(path)
    plt.close(fig)


def plot_routing_split(rows: list[dict], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    labels = [r["short"] for r in rows][::-1]
    shares = [100 * r["to_opus_share"] for r in rows][::-1]
    y = list(range(len(rows)))
    ax.barh(y, shares, color=ARM_COLOR["opus"], height=0.66, zorder=3)
    ax.set_yticks(y, labels)
    ax.set_xlabel("share of held-out items sent to Opus 5.5 medium (%)")
    ax.set_xlim(0, 100)
    ax.grid(axis="x", zorder=0)
    for yi, r in zip(y, rows[::-1]):
        ax.annotate(f"{r['to_opus']}/{r['n']}", (100 * r["to_opus_share"], yi),
                    xytext=(6, 0), textcoords="offset points", ha="left", va="center",
                    fontsize=8, color=INK)
    ax.set_title("Routing split: items sent to Opus (the rest went to Luna)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_scorecard(rows: list[dict], path: Path) -> None:
    """Win / tie / loss on accuracy, cost, and latency (p50) vs each baseline."""
    dims = [("acc_score", "accuracy"), ("cost_score", "cost"), ("lat_score", "latency p50")]
    col_labels = [f"vs Sonnet\n{d}" for _, d in dims] + [f"vs Opus\n{d}" for _, d in dims]
    data = []
    for r in rows:
        data.append([r["vs"]["sonnet"][k] for k, _ in dims] + [r["vs"]["opus"][k] for k, _ in dims])
    color = {"win": WIN_FILL, "tie": TIE_FILL, "loss": LOSS_FILL}
    text_color = {"win": "#0B5A2A", "tie": INK, "loss": "#8A2B12"}
    fig, ax = plt.subplots(figsize=(11.2, 5.8))
    ax.set_xlim(0, 6)
    ax.set_ylim(0, len(rows))
    ax.set_xticks([i + 0.5 for i in range(6)], col_labels, rotation=0, ha="center")
    ax.set_yticks([len(rows) - 1 - i + 0.5 for i in range(len(rows))], [r["short"] for r in rows])
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i, row in enumerate(data):
        yi = len(rows) - 1 - i
        for j, val in enumerate(row):
            ax.add_patch(plt.Rectangle((j, yi), 1, 1, facecolor=color[val],
                                       edgecolor="white", linewidth=1.2))
            ax.text(j + 0.5, yi + 0.5, val, ha="center", va="center", fontsize=9,
                    color=text_color[val], fontweight="bold")
    ax.set_title("Scorecard: win / tie / loss on each dimension (CI-based; latency uses p50)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def md_vs_table(rows: list[dict], baseline: str, baseline_label: str) -> list[str]:
    b = baseline
    bl = baseline_label
    lines = [
        f"| dataset | n | Routed | {bl} | \u0394pp | 95% CI | Routed $ | {bl} $ | cost \u0394% | 95% CI | Routed p50 | {bl} p50 | p50 \u0394% | 95% CI | verdict |",
        "|---|---:|---:|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---|---|",
    ]
    for r in rows:
        a_r, a_b = r["arms"]["routed"], r["arms"][b]
        v = r["vs"][b]
        lines.append(
            f"| {r['label']} | {r['n']} | {rate(a_r['pass_rate'])} | {rate(a_b['pass_rate'])} | "
            f"{pp(v['dquality_pp'])} | {ci_pp(v['dquality_pp_lo'], v['dquality_pp_hi'])} | "
            f"{usd(a_r['answers_usd'])} | {usd(a_b['answers_usd'])} | {pct1(v['dcost_pct'])} | "
            f"{ci_pct(v['dcost_lo'], v['dcost_hi'])} | {sec(a_r['p50_ms'])} | {sec(a_b['p50_ms'])} | "
            f"{pct1(v['dp50_pct'])} | {ci_pct(v['dp50_lo'], v['dp50_hi'])} | {v['verdict']} |"
        )
    return lines


def md_dim_table(rows: list[dict], baseline: str, field: str, lo: str, hi: str,
                 fmt, extra_cols: list[tuple[str, callable]] | None = None) -> list[str]:
    header = ["dataset", "n", "\u0394", "95% CI", "call"]
    extras = extra_cols or []
    for name, _ in extras:
        header.insert(-1, name) if False else None
    # keep extras before call
    names = ["dataset", "n"] + [n for n, _ in extras] + ["\u0394", "95% CI", "call"]
    align = ["---|", "---:|"] + ["---:|" if "s" in n.lower() or "$" in n or "\u0394" in n or "p5" in n else "---|"
                                  for n, _ in extras] + ["---:|", "---|", "---|"]
    # simpler fixed alignment
    lines = [
        "| " + " | ".join(names) + " |",
        "|" + "|".join(["---" if i < 1 else "---:" if i != len(names) - 1 and i != len(names) - 2 else "---"
                        for i in range(len(names))]) + "|",
    ]
    # Fix alignment row more carefully
    aligns = ["---", "---:"] + ["---:" for _ in extras] + ["---:", "---", "---"]
    lines[1] = "|" + "|".join(aligns) + "|"
    for r in rows:
        v = r["vs"][baseline]
        extra_vals = [fn(r, v) for _, fn in extras]
        if field.startswith("dquality"):
            call = v["acc_call"]
        elif field.startswith("dcost"):
            call = v["cost_call"]
        elif field.startswith("dp50"):
            call = v["lat_call"]
        else:
            call = v["lat_p95_call"]
        cells = [r["label"], str(r["n"]), *extra_vals, fmt(v[field]),
                 (ci_pp if field.startswith("dquality") else ci_pct)(v[lo], v[hi]), call]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def write_markdown(rows: list[dict], agg: dict, images: dict[str, str]) -> str:
    cs_s = {d: count_scores(rows, "sonnet", d) for d in ("accuracy", "cost", "latency")}
    cs_o = {d: count_scores(rows, "opus", d) for d in ("accuracy", "cost", "latency")}

    def tally(c: dict) -> str:
        return f"{c['win']} win / {c['tie']} tie / {c['loss']} loss"

    # hashes (short, as in RESULTS-more-datasets.md)
    hash_bits = ", ".join(f"{r['label']} `{r['router_config_sha256'][:8]}`" for r in rows)

    headline = (
        "Always picking the most powerful model is a habit that comes from flat-rate desktop plans, "
        "where Opus and Luna feel like they cost the same. Under pay-as-you-go they do not. This "
        "benchmark puts an automatically tuned router \u2014 Luna or Opus, never Sonnet, with rules "
        "frozen from 40 dev items \u2014 next to always-Sonnet and always-Opus on nine held-out "
        "datasets. Accuracy, cost, and latency are given equal weight. Against Opus, routing is "
        "cheaper and faster on every dataset; it trails on accuracy on eight of nine, with DROP the "
        "exception (a 2-point gap whose 95% confidence interval includes zero). Against Sonnet the "
        "tradeoff depends on the dataset: Banking77 is cheaper and faster with no measurable accuracy "
        "loss; IFEval is faster with no measurable difference in accuracy or cost; BigCodeBench is 22 "
        "points more accurate but more than three times as expensive and more than twice as slow; "
        "MMLU-Pro and BIG-Bench Hard show where a router tuned on 40 dev items goes wrong."
    )

    lines = [
        "# COM322 Benchmark: Routed vs Sonnet and Routed vs Opus",
        "",
        "Measured held-out numbers only. No new Bedrock calls. Accuracy, cost, and latency have equal weight. "
        "A \u0394 whose paired-bootstrap 95% CI spans 0 is a tie (\u201cas good\u201d / \u201csimilar cost\u201d / \u201csimilar\u201d latency). "
        "The latency scorecard uses median (p50); p95 is reported alongside it.",
        "",
        headline,
        "",
        "## Scorecard",
        "",
        "Per dataset, win / tie / loss on each of the three dimensions, against each baseline. "
        "Accuracy: win if the \u0394pp CI is entirely above 0, loss if entirely below 0, otherwise tie. "
        "Cost: win if the cost \u0394% CI is entirely below 0 (cheaper), loss if entirely above 0, otherwise tie. "
        "Latency: the same rule on p50 \u0394% (negative = faster).",
        "",
        f"![Scorecard]({images['scorecard']})",
        "",
        "| baseline | accuracy | cost | latency (p50) |",
        "|---|---|---|---|",
        f"| Routed vs Sonnet | {tally(cs_s['accuracy'])} | {tally(cs_s['cost'])} | {tally(cs_s['latency'])} |",
        f"| Routed vs Opus | {tally(cs_o['accuracy'])} | {tally(cs_o['cost'])} | {tally(cs_o['latency'])} |",
        "",
        "| dataset | vs Sonnet accuracy | cost | latency p50 | vs Opus accuracy | cost | latency p50 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        s, o = r["vs"]["sonnet"], r["vs"]["opus"]
        lines.append(
            f"| {r['label']} | {s['acc_score']} | {s['cost_score']} | {s['lat_score']} | "
            f"{o['acc_score']} | {o['cost_score']} | {o['lat_score']} |"
        )

    # Accuracy
    lines += [
        "",
        "## Accuracy",
        "",
        "Paired-bootstrap 95% CI on Routed \u2212 baseline, in percentage points. "
        "A CI that spans 0 is a tie, even when the point estimate is not zero.",
        "",
        f"![Accuracy \u0394pp]({images['accuracy']})",
        "",
        "### Routed vs Sonnet",
        "",
    ]
    lines += md_dim_table(
        rows, "sonnet", "dquality_pp", "dquality_pp_lo", "dquality_pp_hi", pp,
        extras := [
            ("Routed", lambda r, v: rate(r["arms"]["routed"]["pass_rate"])),
            ("Sonnet", lambda r, v: rate(r["arms"]["sonnet"]["pass_rate"])),
        ],
    )
    lines += [
        "",
        "### Routed vs Opus",
        "",
    ]
    lines += md_dim_table(
        rows, "opus", "dquality_pp", "dquality_pp_lo", "dquality_pp_hi", pp,
        [
            ("Routed", lambda r, v: rate(r["arms"]["routed"]["pass_rate"])),
            ("Opus", lambda r, v: rate(r["arms"]["opus"]["pass_rate"])),
        ],
    )

    # Cost
    lines += [
        "",
        "## Cost",
        "",
        "Held-out answer cost only (the 300 answers, or 297 on BigCodeBench), not phase-A or dev spend. "
        "\u0394% is Routed relative to the baseline, with a paired-bootstrap 95% CI. "
        "IFEval vs Sonnet is a tie: the point estimate is cheaper, but the CI includes both a saving and an increase.",
        "",
        f"![Cost \u0394%]({images['cost']})",
        "",
        "### Routed vs Sonnet",
        "",
    ]
    lines += md_dim_table(
        rows, "sonnet", "dcost_pct", "dcost_lo", "dcost_hi", pct1,
        [
            ("Routed $", lambda r, v: usd(r["arms"]["routed"]["answers_usd"])),
            ("Sonnet $", lambda r, v: usd(r["arms"]["sonnet"]["answers_usd"])),
        ],
    )
    lines += [
        "",
        "### Routed vs Opus",
        "",
    ]
    lines += md_dim_table(
        rows, "opus", "dcost_pct", "dcost_lo", "dcost_hi", pct1,
        [
            ("Routed $", lambda r, v: usd(r["arms"]["routed"]["answers_usd"])),
            ("Opus $", lambda r, v: usd(r["arms"]["opus"]["answers_usd"])),
        ],
    )

    # Latency
    lines += [
        "",
        "## Latency",
        "",
        "Median (p50) and 95th percentile (p95) latency, as \u0394% of the baseline, with paired-bootstrap 95% CI. "
        "The scorecard uses p50 only. Negative means Routed is faster.",
        "",
        f"![Latency \u0394% for p50 and p95]({images['latency']})",
        "",
        "### Routed vs Sonnet",
        "",
        "| dataset | n | Routed p50 | Sonnet p50 | p50 \u0394% | 95% CI | call | Routed p95 | Sonnet p95 | p95 \u0394% | 95% CI |",
        "|---|---:|---:|---:|---:|---|---|---:|---:|---:|---|",
    ]
    for r in rows:
        a_r, a_b, v = r["arms"]["routed"], r["arms"]["sonnet"], r["vs"]["sonnet"]
        lines.append(
            f"| {r['label']} | {r['n']} | {sec(a_r['p50_ms'])} | {sec(a_b['p50_ms'])} | "
            f"{pct1(v['dp50_pct'])} | {ci_pct(v['dp50_lo'], v['dp50_hi'])} | {v['lat_call']} | "
            f"{sec(a_r['p95_ms'])} | {sec(a_b['p95_ms'])} | {pct1(v['dp95_pct'])} | "
            f"{ci_pct(v['dp95_lo'], v['dp95_hi'])} |"
        )
    lines += [
        "",
        "### Routed vs Opus",
        "",
        "| dataset | n | Routed p50 | Opus p50 | p50 \u0394% | 95% CI | call | Routed p95 | Opus p95 | p95 \u0394% | 95% CI |",
        "|---|---:|---:|---:|---:|---|---|---:|---:|---:|---|",
    ]
    for r in rows:
        a_r, a_b, v = r["arms"]["routed"], r["arms"]["opus"], r["vs"]["opus"]
        lines.append(
            f"| {r['label']} | {r['n']} | {sec(a_r['p50_ms'])} | {sec(a_b['p50_ms'])} | "
            f"{pct1(v['dp50_pct'])} | {ci_pct(v['dp50_lo'], v['dp50_hi'])} | {v['lat_call']} | "
            f"{sec(a_r['p95_ms'])} | {sec(a_b['p95_ms'])} | {pct1(v['dp95_pct'])} | "
            f"{ci_pct(v['dp95_lo'], v['dp95_hi'])} |"
        )

    # Combined comparison tables (original brief)
    lines += [
        "",
        "## Routed vs Sonnet, per dataset",
        "",
        "Costs are the held-out answers only. Verdict combines the cost call and the accuracy call, both CI-based. "
        "Median latency is shown here; p95 is in the Latency section.",
        "",
    ]
    lines += md_vs_table(rows, "sonnet", "Sonnet")
    lines += [
        "",
        "## Routed vs Opus, per dataset",
        "",
    ]
    lines += md_vs_table(rows, "opus", "Opus")

    # Scatter
    lines += [
        "",
        "## Accuracy \u0394pp vs cost \u0394%",
        "",
        "One point per dataset. The upper-left quadrant is cheaper and more accurate. "
        "No dataset vs Opus lands there. Vs Sonnet, Banking77 is the closest: cheaper, with an accuracy CI that includes zero.",
        "",
        f"![Accuracy \u0394pp vs cost \u0394%]({images['scatter']})",
        "",
    ]

    # Pass rates
    lines += [
        "## Pass rates, all four arms",
        "",
        f"![Pass rates for Luna, Sonnet, Opus, and Routed]({images['pass_rates']})",
        "",
        "| dataset | n | Luna | Sonnet | Opus | Routed |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['label']} | {r['n']} | {rate(r['arms']['luna']['pass_rate'])} | "
            f"{rate(r['arms']['sonnet']['pass_rate'])} | {rate(r['arms']['opus']['pass_rate'])} | "
            f"{rate(r['arms']['routed']['pass_rate'])} |"
        )

    # Routing split
    lines += [
        "",
        "## Routing split",
        "",
        "The router picks only Luna or Opus. Share sent to Opus 5.5 medium; the rest went to GPT-6 Luna (none).",
        "",
        f"![Share sent to Opus]({images['routing']})",
        "",
        "| dataset | n | to Opus | to Luna | share to Opus |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        to_luna = r["n"] - r["to_opus"]
        lines.append(
            f"| {r['label']} | {r['n']} | {r['to_opus']} | {to_luna} | {100 * r['to_opus_share']:.1f}% |"
        )

    # Aggregates
    lines += [
        "",
        "## Aggregates across datasets",
        "",
        "Total cost is the sum of held-out answer costs across all nine datasets (2,697 scorable items). "
        "Mean pass rate is unweighted: each dataset counts once, including BigCodeBench (n = 297).",
        "",
        "| arm | total held-out answer cost | unweighted mean pass rate |",
        "|---|---:|---:|",
        f"| Luna | {usd(agg['usd']['luna'])} | {rate(agg['mean_pr']['luna'])} |",
        f"| Sonnet | {usd(agg['usd']['sonnet'])} | {rate(agg['mean_pr']['sonnet'])} |",
        f"| Routed | {usd(agg['usd']['routed'])} | {rate(agg['mean_pr']['routed'])} |",
        f"| Opus | {usd(agg['usd']['opus'])} | {rate(agg['mean_pr']['opus'])} |",
        "",
        "Relative to the summed baselines: Routed costs "
        f"{pct1(100 * (agg['usd']['routed'] / agg['usd']['sonnet'] - 1))} vs Sonnet and "
        f"{pct1(100 * (agg['usd']['routed'] / agg['usd']['opus'] - 1))} vs Opus, at an unweighted mean pass rate "
        f"{pp(100 * (agg['mean_pr']['routed'] - agg['mean_pr']['sonnet']))} pp vs Sonnet and "
        f"{pp(100 * (agg['mean_pr']['routed'] - agg['mean_pr']['opus']))} pp vs Opus.",
        "",
    ]

    # Caveats
    lines += [
        "## Caveats",
        "",
        "- The router picks only Luna or Opus, never Sonnet. A three-way router is a different experiment.",
        "- Each router was derived from 40 dev items and frozen before any held-out routed answer. Held-out ran once.",
        "- MMLU-Pro and BIG-Bench Hard are routing failures: categories in which Opus has the held-out lead were tiered to Luna on the dev evidence, and Routed lost 14 to 17 points vs Opus.",
        "- On CLINC150 the Decider labelled 188 of 300 items `out_of_scope`; the gold set has 55 out-of-scope items. The routed arm is therefore Opus-heavy.",
        "- ARC is at ceiling: Sonnet 300/300, Opus 299/300, Luna and Routed 292/300. Routing can only trade a small accuracy gap for cost and latency.",
        "- HotpotQA was stopped at dev because the measured full-run projection was $11.81, above the $10 cap. GPQA was skipped because the dataset is gated.",
        "- BigCodeBench n = 297 of 300 held-out items. Three canonical solutions fail offline (network) and are masked in every arm.",
        "- Model cells: Luna = GPT-6 Luna, effort none; Opus = Opus 5.5 medium; Sonnet = Sonnet 5.5 medium. All on Bedrock `us-east-1`.",
        "- Total ledger spend: ARC \u2248 $2.33; the other datasets $56.79; running ledger \u2248 $285.13 of the $500 Bedrock budget (the branch ledger includes the ARC inheritance).",
        "- Tables report held-out answer cost, which is only the always-arm and routed-arm answers, not criteria derivation or dev runs.",
        "",
        "## Reproducibility",
        "",
        "- Repo: `aletheia/reinvent-2026-eval-driven-routing` (fork).",
        "- Result sources: `feat/more-datasets` at `140c1b7` for SQuAD 2.0, IFEval, BigCodeBench, MMLU-Pro, BIG-Bench Hard, DROP, CLINC150, and Banking77 "
        "(`demo/data/<ds>/heldout_<ds>.result.json`); ARC from `feat/arc-dataset` at `08c4744` "
        "(`demo/data/arc/heldout_arc/result.arc_v2.json`, copied to `demo/data/summary/arc.result.arc_v2.08c4744.json`).",
        "- This report and the figures under `docs/benchmark/` are produced by `demo/benchmark_report.py` from those JSONs ($0).",
        "- Analysis scripts: `demo/ds_run.py analyse --set heldout_<ds>` (paired bootstrap, 2,000 resamples; Wilson 95% CI on each arm) and, for ARC, `demo/arc_run.py analyse --criteria v2 --set heldout_arc`. Cross-dataset summary: `demo/summarise_more_datasets.py`.",
        f"- Frozen router config sha256: {hash_bits}.",
        "- The plan D frozen router `201743fe\u2026f024c27` was left untouched.",
        "- Cheap tier: `gpt-6-luna:none`. Strong tier: `opus-5.5:medium`. Sonnet baseline: `sonnet-5.5:medium`. Region: Bedrock `us-east-1`.",
        "- Pre-registrations: `DATASETS-arc.md` and `DATASETS-*.md` for the later datasets. Method notes: `RESULTS-arc.md`, `RESULTS-more-datasets.md`.",
        "",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    rows = load_all()
    agg = aggregates(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    style_rc()
    images = {
        "scorecard": "docs/benchmark/scorecard.png",
        "accuracy": "docs/benchmark/accuracy-delta.png",
        "cost": "docs/benchmark/cost-delta.png",
        "latency": "docs/benchmark/latency-delta.png",
        "scatter": "docs/benchmark/scatter-accuracy-vs-cost.png",
        "pass_rates": "docs/benchmark/pass-rates.png",
        "routing": "docs/benchmark/routing-split.png",
    }
    plot_scorecard(rows, OUT_DIR / "scorecard.png")
    plot_delta_panels(rows, "dquality_pp", "dquality_pp_lo", "dquality_pp_hi",
                      "accuracy \u0394pp (positive = Routed more accurate)",
                      OUT_DIR / "accuracy-delta.png", good_when_negative=False, fmt=pp)
    plot_delta_panels(rows, "dcost_pct", "dcost_lo", "dcost_hi",
                      "cost \u0394% (negative = Routed cheaper)",
                      OUT_DIR / "cost-delta.png", good_when_negative=True, fmt=pct1)
    plot_latency_panels(rows, OUT_DIR / "latency-delta.png")
    plot_scatter(rows, OUT_DIR / "scatter-accuracy-vs-cost.png")
    plot_pass_rates(rows, OUT_DIR / "pass-rates.png")
    plot_routing_split(rows, OUT_DIR / "routing-split.png")
    OUT_MD.write_text(write_markdown(rows, agg, images), encoding="utf-8")
    print(f"wrote {OUT_MD.relative_to(ROOT)}")
    for name in images.values():
        print(f"wrote {name}")
    # compact dump for the Page
    summary = []
    for r in rows:
        summary.append({
            "key": r["key"], "short": r["short"], "label": r["label"], "n": r["n"],
            "sha": r["router_config_sha256"],
            "to_opus": r["to_opus"],
            "arms": {a: {"pass": r["arms"][a]["pass"], "pr": r["arms"][a]["pass_rate"],
                         "usd": r["arms"][a]["answers_usd"],
                         "p50_ms": r["arms"][a]["p50_ms"], "p95_ms": r["arms"][a]["p95_ms"],
                         "wilson": r["arms"][a]["wilson95"]} for a in ARMS},
            "vs": r["vs"],
        })
    dump = Path("/tmp/benchmark_numbers.json")
    dump.write_text(json.dumps({"rows": summary, "aggregates": agg}, indent=1) + "\n")
    print(f"wrote {dump}")


if __name__ == "__main__":
    main()
