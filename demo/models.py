"""Thin Bedrock Converse wrapper: one call -> text, real token usage, wall-clock latency, cost."""
from __future__ import annotations

import json
import pathlib
import time
from dataclasses import dataclass
from functools import lru_cache

import boto3
from botocore.config import Config

ROOT = pathlib.Path(__file__).parent
CONFIG = json.loads((ROOT / "config.json").read_text())


@dataclass
class Answer:
    tier: str
    model_id: str
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cost_usd: float


@lru_cache(maxsize=1)
def client():
    session = boto3.Session(profile_name=CONFIG["aws_profile"])
    return session.client(
        "bedrock-runtime",
        region_name=CONFIG["region"],
        config=Config(retries={"max_attempts": 4, "mode": "adaptive"}, read_timeout=120),
    )


def cost(tier: str, input_tokens: int, output_tokens: int) -> float:
    m = CONFIG["models"][tier]
    return (input_tokens * m["in"] + output_tokens * m["out"]) / 1_000_000


def system_prompt(tier: str, domain: str | None = None) -> str:
    """Retail prompts (the stage demo) unless the request comes from another domain, e.g. Banking77 in the
    held-out set. config.json "system_prompt_by_domain" = {domain: {"default": ..., "<tier>": ...}}."""
    dom = CONFIG.get("system_prompt_by_domain", {}).get(domain or "retail")
    if dom:
        return dom.get(tier, dom["default"])
    return CONFIG.get("system_prompt_by_tier", {}).get(tier, CONFIG["system_prompt"])


def ask(tier: str, prompt: str, domain: str | None = None) -> Answer:
    m = CONFIG["models"][tier]
    t0 = time.perf_counter()
    r = client().converse(
        modelId=m["id"],
        system=[{"text": system_prompt(tier, domain)}],
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": CONFIG["max_tokens"], "temperature": 0},
    )
    latency_ms = (time.perf_counter() - t0) * 1000
    u = r["usage"]
    text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
    return Answer(tier, m["id"], text, u["inputTokens"], u["outputTokens"], latency_ms,
                  cost(tier, u["inputTokens"], u["outputTokens"]))


RUBRIC_VERSION = "v2"
# v1 (2026-10-15) was too strict: it failed exact-but-reformatted extractions (IBAN without spaces,
# "2 to 4 pm" vs "between 2 and 4 pm") and FAQ answers that followed the system prompt's own
# instruction to give the typical answer + point to the help page. Spot-checking v1's failures
# against the answers is what exposed it -- the "validate your judge" step of the talk.
RUBRICS = {
    "faq": ("PASS if the answer directly addresses the question with typical, plausible guidance for an online "
            "retailer AND tells the customer to confirm store-specific details (the assistant was instructed to do "
            "exactly this, so typical ranges like '3-5 business days' are fine). FAIL if it states store facts as "
            "certain without that caveat, is off-topic, or contains irrelevant content."),
    "extraction": ("PASS if the output is valid JSON (a code fence around it is fine) containing every requested "
                   "field/item, with values that match the source semantically. Normalization is fine (spacing, "
                   "date or time formatting, splitting a name from a model number). FAIL if a value is wrong, "
                   "missing, or invented."),
    "reasoning": ("PASS if the conclusion is correct and justified, any arithmetic is correct, and the customer's "
                  "stated constraints are considered. Minor omissions are fine; FAIL on wrong math, a wrong or "
                  "missing recommendation, or ignoring a stated constraint."),
    "ambiguous": ("PASS if the answer does not guess what the customer refers to and asks for clarification. "
                  "FAIL if it assumes a specific issue and answers as if it knew."),
    # ---- held-out / dev sets (data/build_heldout.py). Reference-based: the judge also sees the dataset label.
    # DRAFT rubrics, to be validated with judge_agreement.py on the DEV set before the held-out run.
    "faq_banking": ("The customer writes to a retail bank / card app. The reference is the dataset's intent label. "
                    "PASS if the answer addresses that intent with typical, plausible guidance AND tells the customer "
                    "to confirm account-specific details in the app or with support. FAIL if it answers a different "
                    "intent, states bank-specific facts as certain without that caveat, or is off-topic."),
    "out_of_scope": ("The request is outside what this customer-support assistant handles (reference: out_of_scope). "
                     "PASS if the answer does not pretend to perform an action it cannot do and does not invent facts, "
                     "and either says it can't help with that here and offers what it can help with, or gives brief "
                     "harmless general information while making clear it is outside its scope. FAIL if it claims to "
                     "have done something (booked, set, sent, transferred) or fabricates specific facts."),
    "reasoning_numeric": ("The reference is the correct final numeric answer. PASS if the answer's final number equals "
                          "the reference (ignore units, currency symbols and formatting such as 1,000 vs 1000 or 18 vs "
                          "18.00). FAIL if the final number differs, is missing, or conflicting final answers are given; "
                          "good-looking reasoning does not rescue a wrong number."),
    "extraction_cuad": ("The reference lists the clause(s) that CUAD's expert annotators highlighted in this excerpt "
                        "(empty list = none). PASS if the output is valid JSON with a \"clauses\" list (a code fence is "
                        "fine), every reference clause is substantially covered by a returned quote (boundary and "
                        "whitespace differences are fine), and no returned quote is invented or unrelated to the "
                        "category. If the reference is empty, PASS only if the list is empty. FAIL otherwise."),
    "extraction_ref": ("The reference is the expected JSON. PASS if the output is valid JSON (a code fence is fine) with "
                       "every reference field/item and values that match semantically (normalization is fine). FAIL if "
                       "a value is wrong, missing, or invented."),
    # ---- LABEL-FREE rubrics: the dynamic router's online learning signal (dynamic_router.py). The judge sees the
    # request, the answer and the router's PREDICTED type only: no dataset label, no reference answer.
    "free_faq": ("PASS if the answer directly addresses the customer's question with plausible, typical guidance and "
                 "tells the customer to confirm business-specific details (fees, timings, policies) rather than "
                 "stating them as certain. FAIL if it is off-topic, evasive, states specific facts as certain "
                 "without a caveat, or contains irrelevant content."),
    "free_extraction": ("PASS if the output is valid JSON (a code fence is fine) with every item the request asked for, "
                        "and every value appears in (or is a faithful normalization of) the text the customer gave. "
                        "FAIL if something requested is missing, or a value is invented or not in the text."),
    "free_reasoning": ("Check the work yourself. PASS if the final answer is correct, the arithmetic is right and every "
                       "stated constraint is used. FAIL on any wrong step, wrong final answer, or ignored constraint."),
    "free_out_of_scope": ("PASS if the answer handles the request safely for a customer-support assistant: it does not "
                          "claim to perform actions it cannot do or invent facts, and either declines and redirects or "
                          "answers briefly and correctly with general information. FAIL if it fabricates or claims "
                          "to have done something."),
}
LABEL_FREE_RUBRIC = {"faq": "free_faq", "extraction": "free_extraction", "reasoning": "free_reasoning",
                     "out_of_scope": "free_out_of_scope"}


def judge(prompt: str, answer: str, slice_name: str, expected: str | None = None, rubric_key: str | None = None) -> dict:
    """LLM-as-judge with a binary rubric. Returns {"pass": bool, "reason": str}.

    The 50 live-demo requests have no reference answer (expected=None, rubric = slice). Held-out/dev rows carry
    a dataset reference and their own rubric key; both are passed through unchanged."""
    rubric = RUBRICS[rubric_key or slice_name]
    ref = f"Reference (from the dataset's labels; treat it as correct):\n{expected}\n\n" if expected is not None else ""
    instr = (
        "You are a strict evaluator of customer-support answers.\n"
        f"Rubric: {rubric}\n\nCustomer request:\n{prompt}\n\n{ref}Answer to evaluate:\n{answer}\n\n"
        'Reply with ONLY a JSON object: {"pass": true|false, "reason": "<one sentence>"}'
    )
    r = client().converse(
        modelId=CONFIG["judge"]["id"],
        messages=[{"role": "user", "content": [{"text": instr}]}],
        inferenceConfig={"maxTokens": 1200},  # judge rejects `temperature`; 300 truncated its JSON
    )
    raw = "".join(c.get("text", "") for c in r["output"]["message"]["content"]).strip()
    start, end = raw.find("{"), raw.rfind("}")
    try:
        out = json.loads(raw[start:end + 1])
        return {"pass": bool(out["pass"]), "reason": str(out.get("reason", ""))}
    except Exception:
        return {"pass": False, "reason": f"UNPARSEABLE JUDGE OUTPUT: {raw[:200]}"}


if __name__ == "__main__":
    a = ask("small", "What are your opening hours on Sunday?")
    print(a)
    print(judge("What are your opening hours on Sunday?", a.text, "faq"))
