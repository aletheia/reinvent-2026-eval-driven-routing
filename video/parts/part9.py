"""Part 9 — Day 90: staying above the floor (script.md, 0:50–0:55)."""
from __future__ import annotations

from board import Board, K, R

META = {"id": "part9", "number": 9, "title": "Day 90: staying above the floor", "time": "0:50 – 0:55"}


def board(static: bool = False) -> Board:
    s = Board(1200, 560)
    y = 170
    labels = [("observe", 70), ("drift?", 340), ("re-benchmark\n(shadow)", 590), ("reviewed\nrollout", 900)]
    widths = [200, 170, 240, 220]
    names = ["observe", "drift", "rebench", "rollout"]
    for i, ((lab, x), ww, nm) in enumerate(zip(labels, widths, names)):
        s.begin(nm, static)
        if i > 0:
            px, pw = labels[i - 1][1], widths[i - 1]
            s.arrow(px + pw, y, x, y)
        s.box(x, y - 55, ww, 110, lab, K, 30)
    s.begin("rollback", static)
    s.poly([(1010, y + 55), (1010, 330), (170, 330), (170, y + 57)], R, 4, arrow=True)
    s.text(590, 375, "alarm → automatic rollback", 30, R)
    s.begin("versions", static)
    s.text(110, 465, "versions:  data · rubric · judge · model+prompt · policy", 30, K, "start")
    return s


ITEMS = [
    {"say": "LUCA", "text":
        "Here's the uncomfortable part. The policy we just built is right on day one. On day ninety, it's quietly "
        "wrong. Traffic changes, models change, and nobody notices. So we need a loop."},
    {"say": "LUCA", "draw": {"Observe.": ["observe"]}, "text":
        "Observe. Sample live traffic on every route, judge it, and publish metrics to CloudWatch: pass rate per "
        "slice, fallback rate, coverage, p95, dollars per acceptable answer. And alarm before a slice gets close "
        "to its floor, not after. This is something you build: Bedrock Evaluations doesn't alarm on production "
        "for you."},
    {"say": "LUCA", "draw": {"Drift triggers.": ["drift"], "Each one triggers": ["rebench"]}, "text":
        "Drift triggers. A change in traffic mix. A new kind of request after a product launch. A new model "
        "version, or a deprecation. A change to the judge or the rubric. Each one triggers a re-benchmark, plus a "
        "regular schedule."},
    {"say": "LUCA", "draw": {"Rollout.": ["rollout"], "rolls back automatically": ["rollback"]}, "text":
        "Rollout. A new candidate runs in shadow on live traffic first. A new policy rolls out gradually with "
        "AppConfig deployment strategies, and rolls back automatically if an alarm fires. And policy changes are "
        "reviewed: the floor owner signs."},
    {"say": "LUCA", "draw": {"Versions.": ["versions"]}, "text":
        "Versions. Every routing decision can be traced back to the data, the rubric, the judge, the model and "
        "prompt, and the policy that approved it. When an auditor asks \"why did this customer get the small "
        "model?\", that's your answer."},
    {"say": "LUCA", "text": "Your turn: name a production failure mode we haven't covered."},
    {"pause": 5.0, "caption": "The room answers…"},
]
