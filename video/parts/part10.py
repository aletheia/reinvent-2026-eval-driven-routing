"""Part 10 — Close (storyboard-v7.md, 0:50–0:53).

“good enough”, not “safe”. The close line is the storyboard's mixed-run sentence.
"""
from __future__ import annotations

from board import Board, K, R, G, B
import tts

META = {"id": "part10", "number": 10, "title": "Close: takeaways", "time": "0:50 – 0:53"}


def board(static: bool = False) -> Board:
    s = Board(1100, 700)
    s.begin("thesis", static=True)
    s.text(40, 50, "A router is an if-statement.", 28, K, "start", weight="bold")
    s.text(40, 100, "Knowing which branch is good enough", 26, G, "start", weight="bold")
    s.text(40, 145, "(within the tolerance you chose) is an eval problem.", 22, G, "start")
    s.begin("lines", static=True)
    lines = [
        (220, "1  “Always the best model” is a flat-plan habit, not a decision", K),
        (280, "2  Measure quality, cost, and latency on your own tasks", K),
        (340, "3  Tune on dev, freeze, test once on held-out", K),
        (400, "4  The router puts the tradeoff in front of you", B),
        (460, "5  Router, cascade, fallback: every switch passes an eval", R),
    ]
    for y, text, color in lines:
        s.text(40, y, text, 22, color, "start", weight="bold")
    s.begin("monday", static=True)
    s.text(40, 560, "Monday: log invocations, sample one type, label it, validate one judge", 20, K, "start")
    s.text(40, 630, "Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy", 18, K, "start")
    return s


ITEMS = tts.spoken_items(10)
