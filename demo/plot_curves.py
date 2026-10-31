"""Slide plots from a simulate.py run: cumulative cost and quality per strategy, and T_k over time.

  uv run --group plot python plot_curves.py stream.heldout.replay     # -> data/sim/stream.heldout.replay.{png,svg}
  uv run --group plot python plot_curves.py shift.heldout.replay      # traffic shift: adds the T_k panel + phases

Reads data/sim/<stem>.csv. Mock runs are stamped "SIMULATED" on the figure so they cannot end up on a slide
by mistake.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import evalsets  # noqa: E402

LABEL = {"always_small": "always Nova Micro", "always_large": "always Sonnet 4.5", "static": "static router",
         "dynamic": "dynamic router"}
TYPES = ["faq", "extraction", "reasoning", "out_of_scope"]


def main(stem: str) -> None:
    path = evalsets.DATA_DIR / "sim" / f"{stem}.csv"
    rows = list(csv.DictReader(open(path)))
    by = defaultdict(list)
    for r in rows:
        by[r["strategy"]].append(r)
    shift = stem.startswith("shift")
    fig, axes = plt.subplots(3 if shift or "dynamic" in by else 2, 1, figsize=(10, 9), sharex=True)
    for s, rs in by.items():
        x = [int(r["step"]) for r in rs]
        axes[0].plot(x, [float(r["cum_cost"]) for r in rs], label=LABEL.get(s, s))
        axes[1].plot(x, [float(r["cum_quality"]) for r in rs], label=LABEL.get(s, s))
    axes[0].set_ylabel("cumulative cost (USD)")
    axes[1].set_ylabel("cumulative pass rate")
    axes[1].axhline(0.90, ls="--", lw=0.8, color="grey")
    axes[0].legend(loc="upper left")
    if len(axes) > 2 and "dynamic" in by:
        rs = by["dynamic"]
        x = [int(r["step"]) for r in rs]
        for k in TYPES:
            axes[2].step(x, [float(r[f"T_{k}"]) for r in rs], where="post", label=f"T_{k}")
        axes[2].set_ylabel("dynamic thresholds T_k")
        axes[2].set_ylim(0.28, 0.72)
        axes[2].legend(loc="upper left", ncol=4)
    if shift:
        src = [r["source"] for r in by[next(iter(by))]]
        start = src.index("gsm8k") + 1
        end = len(src) - src[::-1].index("gsm8k")
        for ax in axes:
            ax.axvspan(start, end, color="orange", alpha=0.12)
        axes[0].text(start, axes[0].get_ylim()[1] * 0.95, " GSM8K burst", va="top")
    axes[-1].set_xlabel("request # (same fixed order for every strategy)")
    title = stem + ("  —  SIMULATED (mock backend), not results" if ".mock" in stem else "")
    fig.suptitle(title)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(path.with_suffix(f".{ext}"), dpi=160)
    print(f"wrote {path.with_suffix('.png')} and .svg")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stream.heldout.replay")
