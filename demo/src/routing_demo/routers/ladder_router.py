"""v3+: the frozen v3 policy plus an online feedback loop (a direction, not a held-out result).

Start from the v3 rule (Luna / Sonnet / Opus per Decider category). Then, per category, move along the ladder
Luna -> Sonnet -> Opus from a sampled judge's verdicts:

  - Quality of the model a category currently uses is judged on a sample (a uniform judge_rate, plus every explored
    request). Each verdict carries weight 1/pi, so the weighted mean (Hajek) is unbiased for the whole traffic.
  - Judged quality below the category's floor, with enough samples: move up one rung.
  - The rung below was explored and its judged quality is at or above floor + margin: move down one rung.
  - Exploration sends a small share of a category's requests to the rung below, so recovery can be seen and the
    confidently wrong are not hidden. A low Decider confidence moves one request up one rung.
  - An unknown category goes to Opus, is never explored and never moves (as in v2 and v3).

The floor of a category is the Opus dev pass rate in that category minus a stated tolerance, so it comes from dev data
only. The controller never receives a dataset item or a label: decide(category, confidence) and
feedback(category, tier, passed, weight), both type-checked. Labels are used by `simulate` for the verdict of the judge
(an oracle, optionally wrong with probability judge_error) and for final scoring.

Everything here replays cached answers, so it costs $0. The judge's own cost is not counted. The traffic is the
held-out set reordered into a stream; the "shift" scenario is a synthetic difficulty drift built from gold labels. It is
a simulation of the mechanism, not a measurement on production traffic.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict, deque
from dataclasses import dataclass

LADDER = ("luna", "sonnet", "opus")


@dataclass
class Params:
    floor: dict            # category -> minimum judged quality of the model in use
    start: dict            # category -> model of the frozen v3 rule
    explore_rate: float = 0.05
    judge_rate: float = 0.10
    window: int = 30       # verdicts kept per (category, model)
    min_samples: int = 8
    cooldown: int = 5      # new verdicts in the category since its last move
    margin: float = 0.03
    conf_floor: float = 0.30   # below this Decider confidence, the request goes one rung up
    default_floor: float = 0.85


@dataclass
class Decision:
    tier: str
    base: str
    explored: bool
    bumped: bool


def _features_only(category, confidence) -> None:
    bad_conf = confidence is not None and (isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence))
    if not isinstance(category, str) or bad_conf:
        raise TypeError("decide() takes (category: str, confidence: float | None) and nothing else")


class LadderRouter:
    def __init__(self, params: Params, rng: random.Random | None = None):
        self.p = params
        self.rng = rng or random.Random(0)
        self.rung = {c: LADDER.index(m) for c, m in params.start.items()}
        self.win = defaultdict(lambda: deque(maxlen=params.window))   # (category, model) -> deque[(weight, verdict)]
        self.since = defaultdict(int)
        self.moves = []   # (category, from_model, to_model, reason, quality)

    def decide(self, category: str, confidence) -> Decision:
        _features_only(category, confidence)
        if category not in self.rung:                       # unknown: strongest, never explored, never moves
            return Decision("opus", "opus", False, False)
        r = self.rung[category]
        base, tier, explored, bumped = LADDER[r], LADDER[r], False, False
        if confidence is not None and confidence < self.p.conf_floor and r < 2:
            tier, bumped = LADDER[r + 1], True
        elif r > 0 and self.rng.random() < self.p.explore_rate:
            tier, explored = LADDER[r - 1], True
        return Decision(tier, base, explored, bumped)

    @staticmethod
    def _q(w):
        sw = sum(x for x, _ in w)
        return sum(x * v for x, v in w) / sw if sw else None

    def quality(self, category: str, model: str):
        w = self.win[(category, model)]
        return (self._q(w), len(w)) if w else (None, 0)

    def feedback(self, category: str, tier: str, passed: bool, weight: float = 1.0) -> None:
        if (not isinstance(category, str) or tier not in LADDER or not isinstance(passed, bool)
                or isinstance(weight, bool) or not isinstance(weight, (int, float))):
            raise TypeError("feedback() takes (category: str, tier: str, passed: bool, weight: float)")
        w = float(weight)
        if not math.isfinite(w) or w <= 0.0:
            raise ValueError("weight must be a finite positive number")
        if category not in self.rung:
            return
        r = self.rung[category]
        tr = LADDER.index(tier)
        if tr not in (r, r - 1):  # ignore low-confidence bumped rungs (r+1) or non-adjacent rungs so they do not pollute windows or cooldown
            return
        self.win[(category, tier)].append((w, 1.0 if passed else 0.0))
        self.since[category] += 1
        if self.since[category] < self.p.cooldown:
            return
        floor = self.p.floor.get(category, self.p.default_floor)
        q, n = self.quality(category, LADDER[r])
        if q is not None and n >= self.p.min_samples and q < floor and r < 2:
            self._move(category, r, r + 1, "judged quality below the floor", q)
            return
        if r > 0:
            ql, nl = self.quality(category, LADDER[r - 1])
            if ql is not None and nl >= self.p.min_samples and ql >= floor + self.p.margin:
                self._move(category, r, r - 1, "the cheaper model held the floor", ql)

    def _move(self, category, r0, r1, why, q) -> None:
        self.moves.append((category, LADDER[r0], LADDER[r1], why, round(q, 3)))
        self.win[(category, LADDER[r0])].clear()      # the model we leave is judged again only after fresh evidence
        self.win[(category, LADDER[r1])].clear()      # do not mix old exploration verdicts with new current-rung verdicts
        self.rung[category] = r1
        self.since[category] = 0
