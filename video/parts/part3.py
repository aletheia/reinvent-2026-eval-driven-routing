"""Part 3 — Evidence: data and judge (script.md, 0:08–0:17)."""
from __future__ import annotations

from board import Board, K, R, G, B, GREY

META = {"id": "part3", "number": 3, "title": "Evidence: data and judge", "time": "0:08 – 0:17"}


def board(static: bool = False) -> Board:
    s = Board(1200, 720)
    s.begin("logs", static)
    s.box(50, 110, 200, 90, "prod logs", K, 30)
    s.arrow(250, 155, 330, 155)
    s.box(330, 110, 170, 90, "sample", K, 30)
    s.begin("pii", static)
    s.text(150, 250, "🔒 PII scrub", 26, K)
    s.begin("slices", static)
    s.arrow(500, 155, 580, 155)
    s.box(580, 100, 560, 110, "", K)
    s.text(860, 140, "slices", 24, GREY)
    s.text(680, 185, "FAQ", 30)
    s.line(760, 150, 760, 200)
    s.text(850, 185, "Extract", 30)
    s.line(940, 150, 940, 200)
    s.text(1040, 185, "Reason", 30)
    s.begin("split", static)
    s.box(620, 240, 210, 70, "select", K, 26)
    s.box(860, 240, 250, 70, "final test", K, 26)
    s.text(865, 345, "split now — prove on the untouched set", 22, GREY)
    s.begin("judge", static)
    s.arrow(860, 365, 860, 425)
    s.box(660, 425, 400, 100, "rubric + judge ⚖", K, 32)
    s.arrow(1060, 475, 1120, 475)
    s.text(1130, 455, "pass", 26, G, "start")
    s.text(1130, 495, "fail", 26, R, "start")
    s.begin("humans", static)
    s.arrow(860, 650, 860, 530, B)
    s.stick(560, 560, B)
    s.text(860, 690, "humans check the judge → count FALSE PASSES", 26, B)
    return s


ITEMS = [
    {"say": "OLIVIER", "text":
        "To answer that question, you need two things: a dataset that looks like your real traffic, and a way to "
        "score answers at scale that you can trust. Let's build both."},
    {"say": "OLIVIER", "draw": {"Step one": ["logs"]}, "text":
        "Step one: real production traffic. Not synthetic prompts that someone wrote on a Friday afternoon. "
        "You sample your logs and remove duplicates. On AWS, that's Bedrock model invocation logging, which sends "
        "prompts and responses to S3. One thing people miss: it's off by default, per account and per Region. "
        "If you turn it on today, you'll have a dataset in a week."},
    {"say": "OLIVIER", "draw": {"Step two": ["pii"]}, "text":
        "Step two, and it's not optional: governance. You need consent to use these prompts for evaluation, a "
        "retention policy, access control. And you scrub personal data before you store it long-term. "
        "On AWS, Comprehend can detect PII and Guardrails can mask it. Neither is a turnkey anonymizer, so check "
        "that the scrubbing actually worked."},
    {"say": "LUCA", "text":
        "That's usually the first question security asks, so it's worth doing first."},
    {"say": "OLIVIER", "draw": {"Step three": ["slices"]}, "text":
        "Step three: we group traffic into slices, meaning groups of requests that are the same kind of job. "
        "You might call them task types or intents. Here: FAQ questions, data extraction, and reasoning. "
        "Each logged request gets tagged with its slice, often straight from the app, like the button or endpoint "
        "that sent it. This matters because the routing decision is made per slice, not per request. "
        "If you don't have slices yet, use your product's intents, or cluster embeddings and have a human name "
        "the clusters."},
    {"say": "OLIVIER", "draw": {"Step four": ["split"]}, "text":
        "Step four: split the data now, before you look at any results. One set to choose models, and a final test "
        "set you don't touch until the very end. If you choose and prove on the same data, you'll fool yourself: "
        "you'll pick the luckiest of many tries."},
    {"say": "OLIVIER", "draw": {"Step five": ["judge"]}, "text":
        "Step five: what does \"acceptable\" mean? Per slice, write a rubric that a business person would sign. "
        "And prefer pass/fail over a score from 1 to 10. It's easier to validate, and much easier to do statistics "
        "on, which you'll see in five minutes. Then a strong model applies that rubric to every answer. "
        "That's LLM-as-a-judge. Bedrock Evaluations supports it, with your own custom metrics."},
    {"say": "OLIVIER", "draw": {"And step six": ["humans"]}, "text":
        "And step six, the one teams skip: never trust a judge you haven't checked. Humans label a few hundred "
        "examples blind, per slice, and you compare. The number to watch is false passes: the judge says pass, "
        "the human says fail. That's the error that lets a cheap model through without anyone noticing. "
        "Bedrock runs the judge for you. It doesn't prove the judge is right on your data."},
    {"say": "LUCA", "text": "We actually got caught by this while building the demo, didn't we?"},
    {"say": "OLIVIER", "text":
        "We did. Our first rubric was too strict. It failed an extraction answer with a perfectly correct IBAN, "
        "because the spaces had been removed. We only found it by reading through the failures. "
        "So: read your judge's failures."},
    {"say": "OLIVIER", "text":
        "Three known biases, quickly. Judges prefer longer answers, they prefer whichever answer they see first, "
        "and they prefer their own model family. So shuffle the order, use a judge from a different family than "
        "your candidates, and version the rubric and the judge. Re-check them whenever either changes."},
    {"say": "LUCA", "text":
        "Question for you all: would you use the same model as one of your candidates and as the judge?"},
    {"pause": 4.0, "caption": "The room answers…"},
    {"say": "LUCA", "text":
        "The answer is no: it tends to favour its own answers. In our demo, the judge is from a different family "
        "than all three candidates."},
]
