"""Shared registry for the SQuAD 2.0 / IFEval / BigCodeBench runs (ds_run.py, ds_criteria.py).

Methodology = ARC v2 (DATASETS-arc.md section 6 + amendment 2026-11-16b), applied per dataset after Luca's
"Evaluate Luna instead of sonnet" and "Apply this methodology also to the other datasets" (16 Nov 2026):
  cheap tier  GPT-6 Luna, effort none   (generic-matrix cell gpt-6-luna:none, smoke-tested request shape)
  strong tier Opus 5.5 medium           (plan D frozen cell, unchanged)
  extra       Sonnet 5.5 medium         (plan D cheap cell; optional always-Sonnet baseline, and the phase A cell)
Same generic system prompt for every arm (config.json generic_matrix.system_prompt, unedited).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import evalsets
import generic_matrix as gm
import heldout_headline as hh
import heldout_plan as hp

DATA = evalsets.DATA_DIR
LUNA = "gpt-6-luna:none"
STRONG = hh.STRONG          # opus-5.5:medium
SONNET = hh.CHEAP           # sonnet-5.5:medium
ARM_CELL = {"luna": LUNA, "opus": STRONG, "sonnet": SONNET}
ARMS = ("luna", "opus", "sonnet", "routed")
CONFIRM = hp.CONFIRM        # LUCA-AUTHORISED-HELDOUT-ONCE
OPUS_MARGIN = 1             # category -> Opus only if opus_pass - luna_pass > 1 on its dev items
QUESTION = "Which kind of request is this?"

DATASETS = {
    "squad": {
        "label": "SQuAD 2.0", "dev": "dev_squad", "heldout": "heldout_squad", "manifest": "squad.manifest.json",
        "doc": "DATASETS-squad.md", "metric": "squad_v2_f1>=0.8", "strata": ("answerable", "unanswerable"),
        # measured output-token analogue (same three cells, same generic prompt): short reading-comprehension
        # answers that end in a 'Final answer:' line
        "analogue_slices": ("long_doc_qa",), "analogue_out_scale": None,
    },
    "ifeval": {
        "label": "IFEval", "dev": "dev_ifeval", "heldout": "heldout_ifeval", "manifest": "ifeval.manifest.json",
        "doc": "DATASETS-ifeval.md", "metric": "ifeval_prompt_strict",
        "strata": ("change_case", "combination", "detectable_content", "detectable_format", "keywords",
                   "language", "length_constraints", "punctuation", "startend"),
        # free-form generation of a few hundred words: pooled measured free-form slices
        "analogue_slices": ("summarization", "multi_turn", "translation"), "analogue_out_scale": None,
    },
    "bcb": {
        "label": "BigCodeBench (instruct, v0.1.4)", "dev": "dev_bcb", "heldout": "heldout_bcb",
        "manifest": "bcb.manifest.json", "doc": "DATASETS-bigcodebench.md", "metric": "bcb_unit_tests_pass@1",
        "strata": ("hard", "other"),
        # MBPP code answers, scaled by the reference-solution length ratio (BigCodeBench / MBPP)
        "analogue_slices": ("code",), "analogue_out_scale": "reference_code_chars",
    },
}


def ds(name: str) -> dict:
    if name not in DATASETS:
        raise SystemExit(f"refused: dataset must be one of {tuple(DATASETS)}")
    return DATASETS[name]


def sets(name: str) -> tuple[str, str]:
    d = ds(name)
    return d["dev"], d["heldout"]


def rows(set_name: str) -> list[dict]:
    return evalsets.load(set_name)


def dataset_of(set_name: str) -> str:
    for k, d in DATASETS.items():
        if set_name in (d["dev"], d["heldout"]):
            return k
    raise SystemExit(f"refused: unknown set {set_name}")


def is_heldout(set_name: str) -> bool:
    return set_name == ds(dataset_of(set_name))["heldout"]


def run_dir(name: str) -> Path:
    return DATA / name


def criteria_file(name: str) -> Path:
    return DATA / f"criteria.{name}.json"


def frozen_file(name: str) -> Path:
    return DATA / f"frozen_router.{name}.json"


def decisions_file(set_name: str) -> Path:
    return DATA / f"router_decisions.{set_name}.json"


def arm_path(set_name: str, arm: str) -> Path:
    return run_dir(dataset_of(set_name)) / set_name / f"{arm}.json"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def plan_d() -> dict:
    fz = json.loads(hh.FROZEN.read_text())
    if hh.config_hash(fz["router"]) != fz["router_config_sha256"]:
        raise SystemExit("refused: plan D frozen file edited (hash mismatch)")
    return fz


def luna_cell() -> dict:
    """gpt-6-luna:none as the generic matrix defines it (price table + smoke-tested request shape)."""
    m, lv = hp._cellmap()[LUNA]
    sm = gm.smoke_ok()[LUNA]
    if not sm.get("ok"):
        raise SystemExit(f"{LUNA} smoke not ok")
    return {"model_id": m["id"], "level": lv, "price_in_out_per_1M": [m["in"], m["out"]],
            "request_shape": sm["shape"], "max_tokens": gm.G["max_tokens_by_level"][lv]}


def cells() -> dict:
    """The three cells as sent: Luna from the generic matrix, Opus + Sonnet exactly as plan D froze them."""
    pd = plan_d()["router"]["cells"]
    return {LUNA: luna_cell(), STRONG: pd[STRONG], SONNET: pd[SONNET]}
