"""Part 8 — v1 → v2 → v3 (storyboard-v7.md, 0:38–0:46).

Nine-dataset means from BENCHMARK.md. Not an AWS architecture board.
"""
from __future__ import annotations

from board import Board, K, R, G, B, GREY
import tts

META = {"id": "part8", "number": 8, "title": "Tuning the router: v1 to v3", "time": "0:38 – 0:46"}


def board(static: bool = False) -> Board:
    s = Board(1200, 720)
    s.begin("rows", static=True)
    s.text(30, 36, "held-out, 2,697 items · vs Opus · mix Luna / Sonnet / Opus", 18, GREY, "start")
    rows = [
        "v1   40 dev   86.3%   $13.20   6.8 pp below, 50.2% cheaper   53.5 / 0 / 46.5",
        "v2   150 dev  91.4%   $22.84   1.7 pp below, 13.8% cheaper   24.0 / 0 / 76.0",
        "v3 L50  lambda $1     90.3%   $14.93   2.8 pp below, 43.7% cheaper   24.5 / 34.0 / 41.5",
        "v3 L80  lambda $5.01  92.5%   $22.91   0.6 pp below, 13.5% cheaper   11.3 / 20.2 / 68.5",
    ]
    y = 90
    for row in rows:
        s.text(30, y, row, 18, K, "start")
        y += 48
    s.begin("dial", static=True)
    s.text(30, 310, "cheapest model, unless a pricier one buys points at no more than lambda", 20, B, "start")
    s.begin("hurt", static=True)
    s.text(30, 380, "what worked", 24, G, "start", weight="bold")
    s.text(30, 420, "pick out of fold · freeze + hash · one generic prompt", 20, K, "start")
    s.text(30, 480, "what hurt", 24, R, "start", weight="bold")
    s.text(30, 530, "a fixed 90% floor: no model reached it", 20, K, "start")
    s.text(30, 570, "in-sample picks lost 1.9–2.9 pts out of fold", 20, K, "start")
    s.text(30, 610, "the judge changes the pick", 20, K, "start")
    s.text(30, 660, "ARC concept questions: dev 16/16, held-out 8 misses", 20, GREY, "start")
    return s


ITEMS = tts.spoken_items(8)
