"""Dynamic router: minimum-quality floor at the lowest cost, learned online from a sampled judge.

Per request:
  1. The Decider gives a predicted type k (faq / extraction / reasoning / out_of_scope) and a confidence.
  2. Route to cheap_tier[k] if confidence >= T_k, else to strong_tier (Opus 5.5).
  3. With probability explore_rate, send the request to the OTHER tier instead (exploration), so the
     controller keeps seeing the cheap tier on low-confidence traffic and can detect recovery.
  4. After answering, a judge scores a sample of responses (judge_rate, plus every explored response if
     judge_explored). The judge is LABEL-FREE: it sees the request, the answer and the predicted type only.
  5. Cheap-tier verdicts for type k go into a sliding window. Once the window has min_samples and at least
     cooldown new verdicts since the last move: quality < floor -> T_k += step; quality > floor + margin ->
     T_k -= step. T_k is clamped to [t_min, t_max].

The controller never receives a dataset item: only (type, confidence) to decide and (type, tier, verdict) as
feedback. Dataset labels are used by the evaluation harness (simulate.py) for final scoring only.
All parameters live in config.json "dynamic_router"; all randomness comes from one seeded RNG.
"""
from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field


@dataclass
class Params:
    types: list[str]
    cheap_tier: dict[str, str]
    strong_tier: str
    t_init: dict[str, float]
    t_min: float = 0.30
    t_max: float = 0.70
    step: float = 0.02
    floor: float = 0.90
    margin: float = 0.03
    window: int = 30
    min_samples: int = 15
    cooldown: int = 5
    judge_rate: float = 0.10
    judge_explored: bool = True
    explore_rate: float = 0.05
    feedback_delay: int = 0
    seed: int = 20261202
    latency_fallback: dict = field(default_factory=lambda: {"enabled": False})

    @classmethod
    def from_config(cls, cfg: dict | None = None, **overrides) -> "Params":
        if cfg is None:
            from models import CONFIG
            cfg = CONFIG["dynamic_router"]
        known = cls.__dataclass_fields__
        kw = {k: v for k, v in cfg.items() if k in known}
        kw.update(overrides)
        return cls(**kw)


def _features_only(type_, confidence) -> None:
    """Guard against label leakage: the controller accepts a predicted-type string and a float, nothing else
    (no dataset item, dict or object that could carry a label, a reference or an id)."""
    if not isinstance(type_, str) or isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise TypeError("DynamicRouter takes router features only: (predicted type: str, confidence: float)")


@dataclass
class Decision:
    tier: str          # tier actually used
    chosen: str        # tier the threshold rule chose (before exploration)
    explored: bool
    judge: bool        # whether this response will be sent to the label-free judge
    type: str
    confidence: float


class DynamicRouter:
    def __init__(self, params: Params, rng: random.Random | None = None):
        if params.latency_fallback.get("enabled"):
            raise NotImplementedError("latency/throttling fallback is a stub (config dynamic_router.latency_fallback)")
        self.p = params
        self.rng = rng or random.Random(params.seed)
        self.t = {k: self._clamp(params.t_init.get(k, 0.45)) for k in params.types}
        self.win = {k: deque(maxlen=params.window) for k in params.types}
        self.since = {k: 0 for k in params.types}
        self.moves: list[tuple[int, str, float, float]] = []  # (feedback #, type, old T, new T)
        self.n_feedback = 0

    def _clamp(self, t: float) -> float:
        return round(min(self.p.t_max, max(self.p.t_min, t)), 6)

    def decide(self, type_: str, confidence: float) -> Decision:
        """Routing decision from router features only. Draws exactly two random numbers per call (stable streams)."""
        _features_only(type_, confidence)
        # an unknown type has no threshold: it goes to the strong tier and is never explored
        cheap, strong = self.p.cheap_tier.get(type_, self.p.strong_tier), self.p.strong_tier
        r_explore, r_judge = self.rng.random(), self.rng.random()
        chosen = cheap if (type_ in self.t and confidence >= self.t[type_]) else strong
        explored = cheap != strong and r_explore < self.p.explore_rate
        tier = (strong if chosen == cheap else cheap) if explored else chosen
        judge = r_judge < self.p.judge_rate or (explored and self.p.judge_explored)
        return Decision(tier, chosen, explored, judge, type_, confidence)

    def feedback(self, type_: str, tier: str, passed: bool) -> None:
        """A label-free judge verdict on one response. Only cheap-tier verdicts move T_k."""
        if not isinstance(passed, bool) or not isinstance(tier, str):
            raise TypeError("feedback takes (type, tier, judge verdict: bool) only")
        _features_only(type_, 0.0)
        self.n_feedback += 1
        if type_ not in self.t or tier != self.p.cheap_tier.get(type_) or tier == self.p.strong_tier:
            return
        w = self.win[type_]
        w.append(bool(passed))
        self.since[type_] += 1
        if len(w) < self.p.min_samples or self.since[type_] < self.p.cooldown:
            return
        q = sum(w) / len(w)
        old = self.t[type_]
        if q < self.p.floor:
            new = self._clamp(old + self.p.step)
        elif q > self.p.floor + self.p.margin:
            new = self._clamp(old - self.p.step)
        else:
            return
        self.since[type_] = 0
        if new != old:
            self.t[type_] = new
            self.moves.append((self.n_feedback, type_, old, new))

    def quality(self, type_: str) -> float | None:
        w = self.win.get(type_)
        return sum(w) / len(w) if w else None
