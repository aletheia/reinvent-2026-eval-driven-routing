"""Part 10 — Close (script.md, 0:55–1:00). Drawing 4 is already on the board; Luca circles two things in blue."""
from __future__ import annotations

import part4
from board import B

META = {"id": "part10", "number": 10, "title": "Close", "time": "0:55 – 1:00"}


def board(static: bool = False):
    s = part4.board(static=True)
    s.begin("circle_floor", static)
    for rx, ry in [(215, 85), (225, 92)]:
        s.ellipse(450, 160, rx, ry, B, 4)
    s.begin("circle_rule", static)
    for pad in (12, 20):                      # two loops, kept below the red "lower bound" text
        s.box(250 - pad, 610 - pad + 4, 700 + 2 * pad, 100 + 2 * pad - 4, "", B, sw=4)
    return s


ITEMS = [
    {"say": "LUCA", "draw": {"If you remember one board": ["circle_floor"], "What proves": ["circle_rule"]}, "text":
        "If you remember one board, it's this one. Three questions. What is acceptable? A human decides. "
        "What proves a cheaper model is acceptable? Evidence, with a lower bound, end to end. How do you stay "
        "there? Observe, re-benchmark, roll out carefully."},
    {"say": "OLIVIER", "text":
        "A router is an if-statement. Knowing which branch is safe is an eval problem."},
    {"say": "LUCA", "text":
        "Measure first. A human sets the floor. Prove each cheap route clears it. Then let the data pick the model."},
    {"say": "OLIVIER", "text":
        "And on Monday morning: turn on invocation logging. Sample 500 requests from your biggest slice. Have "
        "humans label 200 of them. Validate one judge. Within a week, you'll know your first safe cheap route."},
    {"say": "LUCA", "text":
        "Everything we drew today, the pipeline, the sample-size calculator, the demo code and the runbook, is "
        "behind this QR code."},
    {"say": "LUCA", "text": "Let's go back to the parking lot first."},
]
