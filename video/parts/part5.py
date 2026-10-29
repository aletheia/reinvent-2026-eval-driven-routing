"""Part 5 — Benchmark, policy, savings (script.md, 0:26–0:34).

The decision grid is pre-drawn on the board before the session (script: "Before the session"), so it is static here.
"""
from __future__ import annotations

from board import Board, K, R, G, B, GREY

META = {"id": "part5", "number": 5, "title": "Benchmark, policy, savings", "time": "0:26 – 0:34"}

COLS = [420, 640, 860]


def board(static: bool = False) -> Board:
    s = Board(1200, 820)
    # pre-drawn grid: labels and lines only
    s.begin("grid", True)
    s.text(COLS[0], 140, "Large", 32)
    s.text(COLS[1], 140, "Medium", 32)
    s.text(COLS[2], 140, "Small", 32)
    s.line(80, 165, 980, 165, K, 3)
    s.line(300, 100, 300, 470, K, 3)
    rows = [("FAQ  60%", [97, 96, 93]), ("Extract  25%", [96, 94, 85]), ("Reason  15%", [95, 86, 70])]
    for i, (name, _) in enumerate(rows):
        y = 230 + i * 75
        s.text(90, y, name, 30, K, "start")
        s.line(80, y + 30, 980, y + 30, "#d9d9d2", 2)
    s.text(90, 455, "cost / req", 30, R, "start")

    for i, (name, vals) in enumerate(rows):
        s.begin(f"row{i + 1}", static)
        for c, v in zip(COLS, vals):
            s.text(c, 230 + i * 75, str(v), 34, G)
    s.begin("costrow", static)
    for c, v in zip(COLS, ["1.0", "0.2", "0.02"]):
        s.text(c, 455, v, 34, R)

    s.begin("c_faq", static)
    s.ellipse(COLS[1], 220, 55, 32, K)
    s.begin("c_ext", static)
    s.ellipse(COLS[1], 295, 55, 32, K)
    s.begin("c_reason", static)
    s.ellipse(COLS[0], 370, 55, 32, K)
    s.begin("f1", static)
    s.text(90, 575, "n = 200 :  0.6×0.2 + 0.25×0.2 + 0.15×1.0  =  0.32   →  −68 %", 30, R, "start")
    s.begin("move", static)
    s.arrow(COLS[1] + 60, 205, COLS[2] - 60, 205, B, 4, dash=True)
    s.ellipse(COLS[2], 220, 55, 32, B, 5)
    s.text(1010, 215, "n=500", 26, B, "start")
    s.text(1010, 248, "LB 90.9 ✓", 26, B, "start")
    s.begin("f2", static)
    s.text(90, 665, "n = 500 :  0.6×0.02 + 0.25×0.2 + 0.15×1.0  =  0.212  →  −79 %", 30, R, "start")
    return s


ITEMS = [
    {"say": "OLIVIER", "draw": {"Here are three": ["row1"], "The traffic mix": ["row2"], "The red row": ["row3"],
                               "These are illustrative": ["costrow"]}, "text":
        "Here are three candidate models, scored by our validated judge on the selection set, slice by slice. "
        "The traffic mix is on the left: 60% FAQ, 25% extraction, 15% reasoning. The red row is cost per request, "
        "relative to Large. These are illustrative numbers, but the shape is typical."},
    {"say": "OLIVIER", "text":
        "One important detail. Each candidate is a model plus its own prompt. A prompt tuned for the big model "
        "often does worse on a small one. In our demo, the smallest model passed 13 out of 30 FAQ questions with "
        "the shared prompt. With its own prompt, it passed 28. Same model. So tune per model, or the comparison "
        "is unfair."},
    {"say": "OLIVIER", "text":
        "And record latency and tokens too, not just pass rate. On AWS, Bedrock batch inference makes these bulk "
        "runs about half price. But it's asynchronous and doesn't support tool calling or prompt caching, so use "
        "normal calls when you need those."},
    {"say": "LUCA", "text":
        "Let's build the policy together. Floor is 90, rule is \"lower bound at or above the floor\". "
        "FAQ row: which is the cheapest model that passes?"},
    {"pause": 4.0, "caption": "The room answers. Some say Small, 93…"},
    {"say": "LUCA", "draw": {"So FAQ goes to Medium": ["c_faq"]}, "text":
        "Small is out, we just proved that. So FAQ goes to Medium."},
    {"say": "LUCA", "text": "Extraction?"},
    {"pause": 2.5, "caption": "The room answers…"},
    {"say": "OLIVIER", "draw": {"94 on 200": ["c_ext"]}, "text": "94 on 200, lower bound 90.6. Passes."},
    {"say": "LUCA", "text": "And reasoning?"},
    {"pause": 2.5, "caption": "The room answers…"},
    {"say": "OLIVIER", "draw": {"95, lower bound": ["c_reason"]}, "text":
        "95, lower bound 91.8. Passes. Medium at 86 doesn't."},
    {"say": "OLIVIER", "draw": {"Cost:": ["f1"]}, "text":
        "Cost: 0.32 of the original. That's 68% cheaper, and every slice is proven above its floor."},
    {"say": "LUCA", "text": "Now, Olivier, what if we label 300 more FAQ examples?"},
    {"say": "OLIVIER", "draw": {"Same 93%": ["move"]}, "text":
        "Same 93%, but on 500 examples. The lower bound goes up to 90.9. That clears the floor."},
    {"say": "OLIVIER", "draw": {"And now we're at": ["f2"]}, "text":
        "And now we're at 0.212. 78.8%, call it 79% cheaper."},
    {"say": "LUCA", "text":
        "So 300 labelled examples were worth 11 points of cost. That's the thing I want every manager in this "
        "room to hear: eval data isn't overhead. It's what unlocks the savings."},
    {"say": "LUCA", "text":
        "And remember your guess at the start. In this workload, only 15% of traffic actually needs the big model."},
    {"say": "LUCA", "text":
        "Now let's be honest about the title. If you average across all traffic, the big model alone scores "
        "96.45%. Our routed policy scores 93.55%. That's about 3 points lower. Every slice is above its floor, "
        "but the average is not identical. That's the contract the floor owner signed. And if those 3 points scare "
        "you, the answer isn't to drop routing. It's that your floor is wrong. Raise it."},
    {"say": "OLIVIER", "text":
        "And two corrections, because the experts in the room are already thinking them."},
    {"say": "OLIVIER", "text":
        "First: this table assumes we know which slice each request belongs to. In production, a router guesses, "
        "and sometimes it's wrong. So we only approve the policy after running the whole path (router, fallback, "
        "prompts, models) on that final test set we never touched."},
    {"say": "OLIVIER", "text":
        "Second: cost per request is a simplification. The real metric is dollars per acceptable answer: real "
        "tokens in and out, retries, the router's own cost, fallbacks. And report coverage, the share of traffic "
        "that actually goes to a cheaper model. A router that sends everything to Large is perfectly safe and "
        "perfectly useless."},
    {"say": "LUCA", "text":
        "And your saving depends on your mix. If FAQ is 30% of your traffic instead of 60%, it's much smaller. "
        "That's why we're not quoting you a number."},
]
