"""Part 6 — Runtime: route or cascade (script.md, 0:34–0:40)."""
from __future__ import annotations

from board import Board, K, R, G

META = {"id": "part6", "number": 6, "title": "Runtime: route or cascade", "time": "0:34 – 0:40"}

Y = 190
BOXES = [(215, 180, "router"), (455, 170, "policy"), (685, 160, "S | M | L"), (905, 220, "guardrails")]


def board(static: bool = False) -> Board:
    s = Board(1400, 780)
    s.begin("route", static)
    s.text(90, Y + 10, "request", 30)
    s.arrow(155, Y, 215, Y)
    for i, (x, w, lab) in enumerate(BOXES):
        s.box(x, Y - 50, w, 100, lab, K, 32)
        nxt = BOXES[i + 1][0] if i + 1 < len(BOXES) else 1185
        s.arrow(x + w, Y, nxt, Y)
    s.text(1250, Y + 10, "answer", 30)

    s.begin("fallback", static)
    s.poly([(305, Y + 55), (305, 330), (765, 330), (765, Y + 55)], R, 4, arrow=True)
    s.text(535, 375, "confidence low → fallback UP to L", 28, R)

    s.begin("cascade", static)
    s.line(60, 440, 1340, 440, "#d9d9d2", 2, dash=True)
    yc = 600
    s.text(95, 505, "alternative:  CASCADE  (no router)", 28, K, "start")
    s.text(90, yc + 10, "request", 28, K, "start")
    s.arrow(205, yc, 265, yc, K, dash=True)
    s.box(265, yc - 40, 90, 80, "S", K, 32, dash=True)
    s.arrow(355, yc, 425, yc, K, dash=True)
    s.box(425, yc - 40, 160, 80, "check", K, 30, dash=True)
    s.arrow(585, yc, 680, yc, G, dash=True)
    s.text(690, yc + 10, "✓  answer", 28, G, "start")
    s.arrow(505, yc + 40, 505, yc + 100, R, dash=True)
    s.text(540, yc + 100, "✗ → L   (pays twice: cost + latency)", 26, R, "start")
    return s


ITEMS = [
    {"say": "OLIVIER", "text":
        "We have a policy. Now, how does it run on each request? There are two patterns."},
    {"say": "OLIVIER", "draw": {"Pattern one": ["route"]}, "text":
        "Pattern one: route first. A router decides the slice, the policy maps the slice to a model. One model "
        "call, plus a small cost for the router. Best when slices are clear and latency is tight."},
    {"say": "OLIVIER", "draw": {"And when the router": ["fallback"]}, "text":
        "And when the router isn't sure, we fall back up, to the big model. Never down."},
    {"say": "OLIVIER", "draw": {"Pattern two": ["cascade"]}, "text":
        "Pattern two: cascade. No router. Always try the small model, check the answer, escalate if the check "
        "fails. Simple, but escalated requests pay twice, in money and in latency. It works best when checking is "
        "cheap, like validating extracted JSON against a schema. And many teams combine them: route first, "
        "cascade only inside the fuzzy slices."},
    {"say": "OLIVIER", "text":
        "Now, the router is a model too. So it gets the same treatment as everything else on this board: its own "
        "accuracy target, measured on the test set. You have a few options: embeddings with a small classifier, "
        "a small LLM prompted to classify, or a decision model."},
    {"say": "OLIVIER", "text":
        "We used Strands Decider, which Strands Labs released at the start of October. It's open weights, "
        "Apache 2.0, on Hugging Face. It doesn't generate text: it picks one option from a list you give it and "
        "returns a confidence score with every decision. And that confidence is exactly what drives this fallback "
        "arrow. Their README says that at confidence 0.9 or above, answers were right about 95% of the time on "
        "their benchmark. That's their benchmark. Measure it on your slices."},
    {"say": "LUCA", "text": "And the threshold for \"low confidence\"?"},
    {"say": "OLIVIER", "text":
        "Chosen from the eval data, like everything else. In our demo, it's 0.45, and I'll show you where it "
        "comes from."},
    {"say": "OLIVIER", "text":
        "A few safety rules. Low confidence goes up, never down. High-risk slices are pinned. Guardrails on every "
        "path, whatever model answers. And put adversarial examples in your eval set, because users and prompt "
        "injections will try to push requests onto the cheap path."},
    {"say": "OLIVIER", "text":
        "One sentence on agents: tool-calling reliability is its own slice, and since agent loops multiply model "
        "calls, routing saves even more there."},
    {"say": "LUCA", "text":
        "Question for the room: your p95 latency budget is one second. Route or cascade?"},
    {"pause": 4.0, "caption": "The room answers…"},
    {"say": "OLIVIER", "text":
        "Route. Cascades roughly double the latency of every escalated request."},
    {"say": "OLIVIER", "text": "Enough drawing. Let's run it."},
]
