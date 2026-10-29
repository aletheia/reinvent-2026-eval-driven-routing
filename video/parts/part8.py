"""Part 8 — AWS reference architecture (script.md, 0:47–0:50).

The runtime row of Drawing 6 is already on the board (static). Grey AWS names go under each box, then one
line for the offline loop.
"""
from __future__ import annotations

from board import Board, K, B, GREY

META = {"id": "part8", "number": 8, "title": "AWS reference architecture", "time": "0:47 – 0:50"}

Y = 190
BOXES = [(215, 180, "router", "Decider on SageMaker/ECS"), (455, 170, "policy", "AWS AppConfig"),
         (685, 160, "S | M | L", "Amazon Bedrock"), (905, 220, "guardrails", "Bedrock Guardrails")]


def board(static: bool = False) -> Board:
    s = Board(1400, 640)
    s.begin("route", True)
    s.text(90, Y + 10, "request", 30)
    s.arrow(155, Y, 215, Y)
    for i, (x, w, lab, _) in enumerate(BOXES):
        s.box(x, Y - 50, w, 100, lab, K, 32)
        nxt = BOXES[i + 1][0] if i + 1 < len(BOXES) else 1185
        s.arrow(x + w, Y, nxt, Y)
    s.text(1250, Y + 10, "answer", 30)

    names = ["aws_router", "aws_policy", "aws_models", "aws_guard"]
    for (x, w, _, aws), step in zip(BOXES, names):
        s.begin(step, static)
        s.text(x + w / 2, Y + 85, aws, 21, GREY, italic=True)

    s.begin("loop", static)
    steps = ["invocation\nlogs", "S3 +\nAthena", "human\nlabels", "Bedrock\nEvaluations", "benchmark\n(Step Functions)",
             "new\npolicy", "reviewed\nAppConfig deploy"]
    widths = [140, 130, 130, 170, 210, 120, 220]
    x, gap, y = 30, 28, 400
    for i, (st, w) in enumerate(zip(steps, widths)):
        col = B if "human" in st or "reviewed" in st else K
        s.box(x, y, w, 110, st, col, 22)
        if i < len(steps) - 1:
            s.arrow(x + w, y + 55, x + w + gap, y + 55)
        x += w + gap
    s.text(700, 570, "blue = a human decides (labels, policy approval)", 22, GREY)
    return s


ITEMS = [
    {"say": "LUCA", "text": "People always ask: how do I build this in my account on Monday?"},
    {"say": "OLIVIER", "draw": {"The router": ["aws_router"]}, "text":
        "The router: a classifier, or Decider self-hosted on SageMaker, ECS or EKS. Decider is open weights. "
        "As of October it's not a managed Bedrock model."},
    {"say": "OLIVIER", "draw": {"The policy": ["aws_policy"]}, "text":
        "The policy: a versioned config in AWS AppConfig. Slice to model, threshold, fallback. Changing the "
        "policy is a reviewed deployment, not a code change."},
    {"say": "OLIVIER", "draw": {"The models": ["aws_models"]}, "text":
        "The models: Amazon Bedrock. And here's a cost lever we found while preparing: for Anthropic models, a "
        "global cross-Region inference profile costs 10% less than a US-only one. Check your data residency "
        "requirements before using it, but it's 10% that costs you nothing in accuracy."},
    {"say": "OLIVIER", "draw": {"Guardrails on every path": ["aws_guard"], "other cost levers": ["loop"]}, "text":
        "Guardrails on every path. And other cost levers stack on top of routing, and you measure them the same "
        "way: prompt caching for long repeated prefixes, batch inference for offline work, and Bedrock Model "
        "Distillation. A distilled model is just one more column in the table."},
    {"say": "LUCA", "text":
        "And the question you're all thinking: why not Bedrock Intelligent Prompt Routing?"},
    {"say": "OLIVIER", "text":
        "Use it when it fits. It routes within a model family, with a quality setting and a fallback model you "
        "configure. Build this when you need your business KPI, a proven floor per slice, candidates across model "
        "families or distilled ones, pinned slices, and an audit trail. They work together: the managed router can "
        "be a column in your table. And whichever you pick: measure the router's cost and latency and include them."},
    {"say": "LUCA", "text": "Where would this break in your account?"},
    {"pause": 5.0, "caption": "The room answers: logging is off, quotas, data residency…"},
]
