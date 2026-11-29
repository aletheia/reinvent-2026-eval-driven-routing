"""Part 6 — Three datasets, router v3 gold (storyboard-v7.md, 0:26–0:33).

Always-arm rates: RESULTS-more-datasets.md and BENCHMARK.md.
v3 gold points: BENCHMARK.md. Not the v2 routed rates 80.7 / 88.0 / 88.9.
"""
from __future__ import annotations

from board import Board, K, R, G, GREY
import tts

META = {"id": "part6", "number": 6, "title": "Three more task sets", "time": "0:26 – 0:33"}


def board(static: bool = False) -> Board:
    s = Board(1200, 720)
    s.begin("frames", static=True)
    frames = [
        (20, "SQuAD 2.0", "n = 300",
         ["Luna 67.0%  Sonnet 77.0%  Opus 88.0%",
          "v3 L50–L86  87.7% (83.5–90.9)",
          "vs Opus +0.3 pp (0.0, +1.0)",
          "cost saved +0.8%"]),
        (410, "IFEval", "n = 300",
         ["Luna 85.0%  Sonnet 87.7%  Opus 94.0%",
          "v3 L50  90.0%  +4.0 pp (+1.0, +7.3)",
          "cost saved +61.4%",
          "v3 L80  93.7%  +0.3 pp  cost +3.2%"]),
        (800, "BigCodeBench", "n = 297",
         ["Luna 49.2%  Sonnet 66.7%  Opus 92.9%",
          "v3 L50  86.9%  +6.1 pp (+3.4, +9.1)",
          "cost saved +18.2%",
          "v3 L60–L86  92.9%  0.0 pp  cost 0.0%"]),
    ]
    for x, name, nline, lines in frames:
        s.box(x, 30, 370, 520, "", K, sw=3)
        s.text(x + 185, 70, name, 22, K, weight="bold")
        s.text(x + 185, 110, nline, 18, GREY)
        yy = 170
        for line in lines:
            s.text(x + 16, yy, line, 16, K, "start")
            yy += 48
        s.text(x + 16, 500, "quality up · cost + latency across", 14, G, "start")
    s.begin("foot", static=True)
    s.text(40, 620, "v3 lambda rule, gold source, held-out once", 22, K, "start", weight="bold")
    s.text(40, 670, "where routing pays depends on the task, and on the lambda you set", 20, R, "start")
    return s


ITEMS = tts.spoken_items(6)
