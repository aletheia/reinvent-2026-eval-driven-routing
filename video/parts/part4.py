"""Part 4 — The floor, and proving it (script.md, 0:17–0:26).

ITEMS is the spoken script (verbatim from script.md, stage directions removed).
`draw` maps a sentence index of that paragraph to the board steps that start drawing then.
"""
from __future__ import annotations

from board import Board, K, R, G, B, GREY

META = {
    "id": "part4",
    "number": 4,
    "title": "The floor, and proving it",
    "time": "0:17 – 0:26",
}


def board(static: bool = False) -> Board:
    s = Board(1200, 760)

    # ---- Luca: the human decision (blue)
    s.begin("owner", static)
    s.stick(110, 110, B)
    s.text(110, 240, "owner", 24, B)
    s.arrow(160, 160, 270, 160, B)
    s.box(270, 105, 360, 110, "", B, sw=5)
    s.text(290, 175, "FLOOR  ≥", 42, B, "start")
    s.line(495, 188, 565, 188, B, 4)          # the empty number
    s.text(578, 175, "%", 42, B, "start")

    s.begin("floor90", static)
    s.text(530, 172, "90", 46, B)

    s.begin("regulated", static)
    s.text(700, 150, "regulated →", 30, B, "start")
    s.text(700, 195, "pinned to Large", 30, B, "start")

    # ---- Olivier: the proof
    y = 480
    x0, x1, lo, hi = 150, 1050, 85, 100
    X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)

    s.begin("axis", static)
    s.text(150, y - 120, "Small on FAQ:  93 %  on  n = 200", 32, K, "start")
    s.line(x0, y, x1, y, GREY, 3)
    for v in [85, 90, 95, 100]:
        s.line(X(v), y - 10, X(v), y + 10, GREY, 3)
        s.text(X(v), y + 45, f"{v}", 24, GREY)

    s.begin("floorline", static)
    s.line(X(90), y - 70, X(90), y + 15, B, 5, dash=True)
    s.text(X(90) + 12, y - 55, "floor 90", 24, B, "start")

    s.begin("measured", static)
    s.circle(X(93), y - 22, 13, G, 5, fill=G)
    s.text(X(93) + 25, y - 12, "93 measured", 26, G, "start")

    s.begin("whisker", static)
    s.line(X(93), y - 22, X(89.4), y - 22, K, 5)          # drawn leftwards only
    s.line(X(89.4), y - 40, X(89.4), y - 4, K, 5)

    s.begin("lowerbound", static)
    s.text(X(89.4) - 20, y + 95, "lower bound 89.4  <  90   ✗", 30, R, "start")

    s.begin("rule", static)
    s.box(250, 610, 700, 100, "RULE:  LOWER BOUND  ≥  FLOOR", K, 42, sw=5)
    return s


ITEMS = [
    # ------------------------------------------------------------ Luca: the human decision
    {"say": "LUCA", "draw": {0: ["owner"]}, "text":
        "Look at the board. Everything Olivier drew is automation. This box is different: it's a person. "
        "This is the only blue thing you'll see today, and blue means a human decision."},
    {"say": "LUCA", "text":
        "The floor is the minimum pass rate a slice must reach. It's a product and risk decision, signed like an SLA, "
        "by someone accountable. It is not a hyperparameter that an engineer tunes until the cost looks nice."},
    {"say": "LUCA", "text":
        "Let's set one together. You run a customer-support bot. What floor would you set for FAQ answers?"},
    {"pause": 5.0, "caption": "The room suggests a floor…"},
    {"say": "LUCA", "draw": {0: ["floor90"]}, "text":
        "Let's say 90. And floors can be different per slice. Some slices don't get routed at all."},
    {"say": "LUCA", "draw": {0: ["regulated"]}, "text":
        "Anything regulated, legal or medical is pinned to the strongest model, maybe with a human review on top. "
        "No cost optimisation there."},
    {"say": "LUCA", "text":
        "So the human has decided. Olivier, how do we know a model is actually above that floor?"},

    # ------------------------------------------------------------ Olivier: the proof
    {"say": "OLIVIER", "text":
        "Let's test that with a question. Our small model scored 93% on 200 FAQ examples. The floor is 90. "
        "Does it pass? Hands up for yes."},
    {"pause": 3.0, "caption": "Hands go up in the room…"},
    {"say": "OLIVIER", "draw": {0: ["axis", "floorline"], 1: ["measured"]}, "text":
        "Most of you said yes. And I'd have said yes too, the first time."},
    {"say": "OLIVIER", "draw": {"Wilson score": ["whisker"], "That's below the floor": ["lowerbound"]}, "text":
        "The answer is no.| 93% on only 200 examples is a noisy measurement. If you ran it again on another 200, "
        "you could easily get 91 or 95.| 89.4% is the 95% lower confidence bound, computed with the Wilson score "
        "interval, which is the standard method for pass rates: it's the lowest the true score could plausibly be, "
        "given only 200 examples. That's below the floor. So we can't prove the small model is safe. Not yet."},
    {"say": "OLIVIER", "draw": {0: ["rule"]}, "text":
        "This is the rule of the talk. You route to the cheapest model whose lower bound clears the floor, "
        "on held-out data. Not its raw score."},
    {"say": "LUCA", "text": "So how much data do I need?"},
    {"say": "OLIVIER", "text":
        "It depends on how close you are to the floor. At 93% against a 90 floor: 200 examples isn't enough, "
        "about 300 just passes, 500 is comfortable. A model at 96% clears it easily with 200. "
        "And one warning: if many requests come from the same user or conversation, they're correlated, "
        "and you need more. There's a method for that, a clustered bootstrap, and it's in the repo."},
    {"say": "OLIVIER", "text":
        "Remember this, because in two minutes, more eval data is going to buy us money."},
]
