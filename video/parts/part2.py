"""Part 2 — The idea (script.md, 0:06–0:08)."""
from __future__ import annotations

from board import Board, K, R

META = {"id": "part2", "number": 2, "title": "The idea", "time": "0:06 – 0:08"}


def board(static: bool = False) -> Board:
    s = Board(1000, 560)
    s.begin("router", static)
    s.text(110, 290, "request", 32)
    s.arrow(180, 280, 300, 280)
    s.box(300, 230, 200, 100, "router", K, 34)
    s.begin("branches", static)
    for y, lab, cost in [(140, "small", "$"), (280, "medium", "$$"), (420, "large", "$$$")]:
        s.arrow(500, 280, 660, y - 8)
        s.text(680, y, lab, 32, K, "start")
        s.text(830, y, cost, 32, R, "start", weight="bold")
    s.begin("question", static)
    s.text(400, 410, "?", 90, K, weight="bold")
    s.text(400, 490, "which branch is SAFE ?", 30)
    return s


ITEMS = [
    {"say": "LUCA", "text":
        "So, Olivier, if the answer is \"use smaller models when you can\", why doesn't everyone just do that?"},
    {"say": "OLIVIER", "draw": {"Let me show you": ["router"]}, "text":
        "Because the routing part looks hard, but it isn't. Let me show you."},
    {"say": "OLIVIER", "draw": {"This is a router": ["branches"], "The hard part": ["question"]}, "text":
        "This is a router. It's an if-statement. Anyone in this room can write it in ten minutes. "
        "The hard part is this question mark: knowing which branch is safe for which request."},
    {"say": "OLIVIER", "text":
        "So this isn't a routing problem. It's an eval problem. A router is an if-statement; knowing which branch "
        "is safe is an eval problem. That's the one sentence we'd like you to take home, and the rest of the hour "
        "is about building the evidence for that question mark."},
]
