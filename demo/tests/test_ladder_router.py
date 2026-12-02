"""v3+ controller: features in, verdicts in, never a dataset item or a label."""
import random

import pytest

from routing_demo.routers.ladder_router import LadderRouter, Params


def mk(start="sonnet", floor=0.8, seed=0, **kw):
    p = Params(floor={"a": floor}, start={"a": start}, explore_rate=0.0, **kw)
    return LadderRouter(p, random.Random(seed))


def feed(r, tier, n, ok, cat="a"):
    for _ in range(n):
        r.feedback(cat, tier, ok, 1.0)


def test_decide_takes_only_category_and_confidence():
    r = mk()
    for bad in (("a", "high"), ("a", True), ("a", False), ("a", float("nan")), ("a", float("inf")), (1, 0.5), (None, 0.5), ({"text": "x"}, 0.5)):
        with pytest.raises(TypeError):
            r.decide(*bad)
    with pytest.raises(TypeError):
        r.decide("a", 0.9, "free text")
    with pytest.raises(TypeError):
        r.decide("a", 0.9, label="x")
    assert r.decide("a", None).tier == "sonnet"


def test_feedback_rejects_labels_and_wrong_types():
    r = mk()
    for args in (("a", "gpt", True), ("a", "sonnet", 1), ("a", "sonnet", "yes"), (3, "sonnet", True),
                 ("a", "sonnet", True, True), ("a", "sonnet", True, "1.0")):
        with pytest.raises(TypeError):
            r.feedback(*args)
    for bad_w in (0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            r.feedback("a", "sonnet", True, bad_w)
    with pytest.raises(TypeError):
        r.feedback("a", "sonnet", True, 1.0, "gold label")


def test_unknown_category_goes_to_opus_and_never_moves():
    r = mk()
    for _ in range(200):
        d = r.decide("zzz", 0.01)
        assert (d.tier, d.explored, d.bumped) == ("opus", False, False)
        r.feedback("zzz", "opus", False, 1.0)
    assert r.moves == [] and "zzz" not in r.rung


def test_moves_up_when_judged_quality_is_below_the_floor():
    r = mk(floor=0.8)
    feed(r, "sonnet", 20, False)
    assert r.moves and r.moves[0][:3] == ("a", "sonnet", "opus")
    assert r.decide("a", 0.9).base == "opus"


def test_does_not_move_up_with_quality_above_floor_or_too_few_samples():
    r = mk(floor=0.8)
    feed(r, "sonnet", 40, True)
    assert r.moves == []
    r2 = mk(floor=0.8, min_samples=8)
    feed(r2, "sonnet", 7, False)
    assert r2.moves == []


def test_opus_cannot_move_up():
    r = mk(start="opus", floor=0.99)
    feed(r, "opus", 50, False)
    assert r.moves == [] and r.decide("a", 0.9).tier == "opus"


def test_moves_down_only_when_explored_rung_clears_floor_plus_margin():
    r = mk(start="opus", floor=0.8, margin=0.05)
    feed(r, "sonnet", 20, True)            # 1.0 >= 0.85
    assert r.moves and r.moves[0][:3] == ("a", "opus", "sonnet")
    r = mk(start="opus", floor=0.8, margin=0.05)
    for i in range(40):                      # 0.8: at the floor, below floor + margin
        r.feedback("a", "sonnet", i % 5 != 0, 1.0)
    assert r.moves == []
    r = mk(start="opus", floor=0.8, margin=0.05)
    feed(r, "luna", 30, True)                # evidence about a rung that is not the one below
    assert r.moves == []


def test_low_confidence_bumps_one_rung_and_exploration_goes_one_below():
    r = mk(start="luna")
    d = r.decide("a", 0.05)
    assert (d.base, d.tier, d.bumped) == ("luna", "sonnet", True)
    assert mk(start="opus").decide("a", 0.05).tier == "opus"   # already at the top
    p = Params(floor={"a": 0.8}, start={"a": "opus"}, explore_rate=1.0)
    d = LadderRouter(p, random.Random(1)).decide("a", 0.9)
    assert (d.tier, d.explored) == ("sonnet", True)
    p = Params(floor={"a": 0.8}, start={"a": "luna"}, explore_rate=1.0)
    assert not LadderRouter(p, random.Random(1)).decide("a", 0.9).explored   # nothing below Luna


def test_weighted_quality_is_the_weighted_mean():
    r = mk()
    r.feedback("a", "sonnet", True, 1.0)
    r.feedback("a", "sonnet", False, 3.0)
    q, n = r.quality("a", "sonnet")
    assert (n, q) == (2, pytest.approx(0.25))


def test_bumped_rung_feedback_is_ignored_and_move_clears_both_rungs():
    r = mk(start="luna", floor=0.8)
    feed(r, "sonnet", 20, False)               # r+1 (bumped) must not pollute sonnet's window or cooldown
    assert r.quality("a", "sonnet") == (None, 0) and r.since["a"] == 0 and r.moves == []
    r2 = mk(start="opus", floor=0.8, margin=0.05)
    feed(r2, "sonnet", 8, True)                # moves opus -> sonnet at min_samples=8; clears both opus and sonnet windows
    assert r2.moves and r2.moves[0][:3] == ("a", "opus", "sonnet")
    assert r2.quality("a", "opus") == (None, 0) and r2.quality("a", "sonnet") == (None, 0)


def test_deterministic_with_a_seed():
    def run(seed):
        p = Params(floor={"a": 0.8}, start={"a": "sonnet"}, explore_rate=0.3)
        r = LadderRouter(p, random.Random(seed))
        out = []
        for i in range(100):
            d = r.decide("a", 0.5)
            out.append((d.tier, d.explored))
            r.feedback("a", d.tier, i % 3 != 0, 1.0)
        return out, r.moves
    assert run(7) == run(7)
    assert run(7) != run(8)
