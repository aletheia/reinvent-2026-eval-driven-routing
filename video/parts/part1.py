"""Part 1 — Intro, hook, the problem (script.md, 0:00–0:06).

Spoken lines are verbatim from script.md. The two "[one sentence: role…]" placeholders are left out.
"""
from __future__ import annotations

from board import Board, K, R, GREY

META = {"id": "part1", "number": 1, "title": "Intro, hook, the problem", "time": "0:00 – 0:06"}


def board(static: bool = False) -> Board:
    s = Board(900, 620)
    s.begin("bar", static)
    s.box(150, 110, 150, 420, "", R)
    s.text(225, 330, "$$$", 64, R, weight="bold")
    s.begin("label", static)
    s.text(360, 170, "100% of traffic", 34, K, "start")
    s.text(360, 215, "→ frontier model", 34, K, "start")
    s.begin("safe", static)
    s.text(370, 295, "\"to be safe\" ?", 34, R, "start")
    s.text(370, 340, "never measured", 26, GREY, "start", italic=True)
    s.begin("guess", static)
    s.text(370, 435, "room guess: ~ ___ %", 32, K, "start")
    s.text(370, 478, "really needs it", 26, K, "start")
    return s


ITEMS = [
    {"say": "LUCA", "text": "Good morning, and thanks for picking a chalk talk. I'm Luca."},
    {"say": "OLIVIER", "text":
        "And I'm Olivier. I'm the one who'll be drawing, so apologies in advance for my handwriting."},
    {"say": "LUCA", "text":
        "Before we start, three quick questions. Hands up: who runs LLMs in production today?"},
    {"pause": 3.0, "caption": "Hands go up in the room…"},
    {"say": "LUCA", "text": "Keep them up if all of that traffic goes to one single model."},
    {"pause": 2.5, "caption": "Many hands stay up…"},
    {"say": "LUCA", "text":
        "Last one. Keep your hand up if you know the accuracy of your cheapest model that could do the job, "
        "measured on your own traffic."},
    {"pause": 3.0, "caption": "Almost all hands go down…"},
    {"say": "LUCA", "text": "That's what this hour is about."},
    {"say": "LUCA", "text":
        "You'll notice our slide doesn't say exactly what the agenda says. The agenda says "
        "\"without losing accuracy\". Our slide says \"within a measured quality budget\". "
        "By the end of the hour you'll see why that's the honest version of the same promise."},
    {"say": "LUCA", "text":
        "Here's the promise. We'll show you how to send each request to the cheapest model that is proven to be "
        "good enough. We won't quote you a magic percentage, because the saving depends on your traffic. "
        "We'll work through one example on the board, and then we'll measure a real one live. "
        "And \"without losing accuracy\" will have a precise meaning: every slice of your traffic stays above a "
        "floor that a human agreed on. It does not mean \"identical to the big model\". "
        "We'll show you exactly where the gap is."},
    {"say": "OLIVIER", "text":
        "One rule: this is a chalk talk, so please interrupt us. If a question needs more time, we'll write it "
        "on the parking lot over there and come back to it at the end."},
    {"say": "LUCA", "draw": {"This is how most teams start": ["bar", "label"], "But think about": ["safe"]}, "text":
        "This is how most teams start. Everything goes to the biggest model, because it feels safe. "
        "But think about what \"safe\" means here. Nobody measured whether the big model was needed. "
        "So it's not safe. It's unknown. And you're paying frontier prices to answer "
        "\"what are your opening hours?\"."},
    {"say": "LUCA", "text":
        "So let me ask you: what makes a request hard? What actually needs a big model?"},
    {"pause": 6.0, "caption": "The room answers: reasoning, ambiguity, long context…"},
    {"say": "LUCA", "text":
        "Good. Now a guess: what percentage of your traffic really needs the big model?"},
    {"pause": 4.0, "caption": "The room guesses a number…"},
    {"say": "LUCA", "draw": {"We'll keep that number": ["guess"]}, "text":
        "We'll keep that number. We'll come back to it."},
]
