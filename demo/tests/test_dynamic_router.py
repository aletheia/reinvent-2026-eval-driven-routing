"""Controller + harness tests. No model calls: mocked judge / mock backend only."""
import copy
import random

import pytest

import evalsets
import simulate
from dynamic_router import DynamicRouter, Params

CHEAP = {"faq": "small", "extraction": "medium", "reasoning": "medium", "out_of_scope": "small"}


def params(**kw):
    base = dict(types=list(CHEAP), cheap_tier=CHEAP, strong_tier="large", t_init={k: 0.45 for k in CHEAP},
                window=10, min_samples=10, cooldown=1, step=0.02, explore_rate=0.0, judge_rate=1.0)
    base.update(kw)
    return Params(**base)


def test_config_defaults_load():
    p = Params.from_config()
    assert (p.t_min, p.t_max, p.floor, p.judge_rate, p.explore_rate) == (0.30, 0.70, 0.90, 0.10, 0.05)
    assert set(p.types) == set(CHEAP) and p.strong_tier == "large"


def test_threshold_rule():
    r = DynamicRouter(params())
    assert r.decide("faq", 0.45).tier == "small"
    assert r.decide("faq", 0.449).tier == "large"
    assert r.decide("reasoning", 0.9).tier == "medium"
    assert r.decide("unknown-type", 0.99).tier == "large"


def test_step_up_and_clamp_at_t_max():
    r = DynamicRouter(params())
    for _ in range(400):
        r.feedback("faq", "small", False)          # mocked judge: always FAIL
    assert r.t["faq"] == 0.70                      # clamped
    steps = [round(b - a, 6) for _, k, a, b in r.moves if k == "faq"]
    assert all(s == 0.02 for s in steps[:-1]) and 0 < steps[-1] <= 0.02
    assert r.t["extraction"] == 0.45               # other types untouched


def test_step_down_and_clamp_at_t_min():
    r = DynamicRouter(params())
    for _ in range(400):
        r.feedback("faq", "small", True)           # always PASS > floor + margin
    assert r.t["faq"] == 0.30


def test_dead_band_and_min_samples():
    r = DynamicRouter(params(window=20, min_samples=20))
    for i in range(19):
        r.feedback("faq", "small", False)
    assert r.t["faq"] == 0.45                      # not enough samples yet
    r2 = DynamicRouter(params(window=100, min_samples=100))
    for i in range(1000):                          # exactly 92% pass in every window: dead band
        r2.feedback("faq", "small", (i % 100) >= 8)
    assert r2.t["faq"] == 0.45 and not r2.moves


def test_cooldown_spaces_moves():
    r = DynamicRouter(params(cooldown=5))
    for _ in range(60):
        r.feedback("faq", "small", False)
    gaps = [b[0] - a[0] for a, b in zip(r.moves, r.moves[1:])]
    assert gaps and all(g >= 5 for g in gaps)


def test_strong_tier_verdicts_do_not_move_t():
    r = DynamicRouter(params())
    for _ in range(100):
        r.feedback("faq", "large", False)
        r.feedback("faq", "medium", False)         # not faq's cheap tier either
    assert r.t["faq"] == 0.45 and not r.moves


def test_clamp_initial_values():
    r = DynamicRouter(params(t_init={"faq": 0.1, "extraction": 0.9, "reasoning": 0.5, "out_of_scope": 0.5}))
    assert r.t["faq"] == 0.30 and r.t["extraction"] == 0.70


def test_exploration_and_judge_rates():
    r = DynamicRouter(params(explore_rate=0.05, judge_rate=0.10, judge_explored=True), random.Random(7))
    ds = [r.decide("faq", 0.9) for _ in range(20000)]
    ex = sum(d.explored for d in ds) / len(ds)
    assert 0.045 < ex < 0.055
    assert all(d.tier == "large" and d.chosen == "small" for d in ds if d.explored)
    assert all(d.judge for d in ds if d.explored)
    jr = sum(d.judge for d in ds if not d.explored) / sum(not d.explored for d in ds)
    assert 0.09 < jr < 0.11
    low = [r.decide("faq", 0.1) for _ in range(5000)]   # below T: explores DOWN to the cheap tier
    assert all(d.tier == "small" for d in low if d.explored) and any(d.explored for d in low)


def test_seeded_reproducible():
    a = [DynamicRouter(params(explore_rate=0.05, judge_rate=0.1), random.Random(1)).decide("faq", 0.5)
         for _ in range(1)]
    r1, r2 = (DynamicRouter(params(explore_rate=0.05, judge_rate=0.1), random.Random(1)) for _ in range(2))
    assert [r1.decide("faq", 0.5) for _ in range(500)] == [r2.decide("faq", 0.5) for _ in range(500)] and a


def test_latency_fallback_is_a_stub():
    with pytest.raises(NotImplementedError):
        DynamicRouter(params(latency_fallback={"enabled": True}))


# ------------------------------------------------------------------ no label leakage
def test_controller_rejects_items_and_dicts():
    r = DynamicRouter(params())
    item = evalsets.load("dev")[0]
    with pytest.raises(TypeError):
        r.decide(item, 0.9)
    with pytest.raises(TypeError):
        r.decide("faq", item)
    with pytest.raises(TypeError):
        r.feedback("faq", "small", item)


def test_controller_module_does_not_touch_datasets():
    src = open(simulate.__file__.replace("simulate.py", "dynamic_router.py")).read()
    for bad in ("evalsets", "expected", "jsonl", "\"slice\"", "['slice']", "source"):
        assert bad not in src.split('"""', 2)[2], bad


class _ById:
    """Backend wrapper: answers/scores from the ORIGINAL items, so poisoned labels only reach the router path."""
    def __init__(self, inner, originals):
        self.inner, self.orig = inner, {r["id"]: r for r in originals}

    def respond(self, item, tier):
        return self.inner.respond(self.orig[item["id"]], tier)

    def final_pass(self, item, tier):
        return self.inner.final_pass(self.orig[item["id"]], tier)

    def judge_free(self, prompt, resp, type_):
        return self.inner.judge_free(prompt, resp, type_)


def _run(rows, originals, seed=5):
    dec = simulate.mock_decisions(originals, seed)
    p = Params.from_config(seed=seed)
    log, summ = simulate.run(rows, dec, _ById(simulate.MockBackend(seed), originals), p, 0.45,
                             {"faq": "small", "extraction": "medium", "reasoning": "large", "fallback": "large"},
                             ("dynamic",))
    return [(r["tier"], r["judged"], r["explored"], tuple(r[f"T_{k}"] for k in simulate.TYPES)) for r in log], summ


def test_poisoned_labels_do_not_change_routing():
    rows = simulate.order(evalsets.load("dev"), "stream", 5)
    poisoned = copy.deepcopy(rows)
    rnd = random.Random(0)
    for r in poisoned:
        r["slice"] = rnd.choice(["faq", "reasoning", "extraction", "out_of_scope"])
        r["expected"] = "POISON"
        r["rubric"] = "POISON"
        r["domain"] = "POISON"
        r["cluster"] = "POISON"
    a, sa = _run(rows, rows)
    b, sb = _run(poisoned, rows)
    assert a == b
    assert sa["dynamic"]["final_T"] == sb["dynamic"]["final_T"]


def test_label_free_judge_gets_no_reference(monkeypatch, tmp_path):
    calls = []

    def fake_judge(prompt, answer, slice_name, expected=None, rubric_key=None):
        calls.append((expected, rubric_key))
        return {"pass": True}

    import models
    monkeypatch.setattr(models, "judge", fake_judge)
    b = simulate.ReplayBackend.__new__(simulate.ReplayBackend)
    b.jf, b.jf_path, b.allow, b.judge_calls, b.judged = {}, tmp_path / "jf.json", True, 0, set()
    b.judge_free("p", simulate.Resp("answer", 0.0, 0.0, "x:small"), "extraction")
    assert calls == [(None, "free_extraction")]
    assert models.LABEL_FREE_RUBRIC.keys() == set(simulate.TYPES)
    assert all("Reference" not in models.RUBRICS[v] for v in models.LABEL_FREE_RUBRIC.values())


def test_replay_without_allow_calls_refuses_to_call(tmp_path):
    b = simulate.ReplayBackend.__new__(simulate.ReplayBackend)
    b.jf, b.jf_path, b.allow, b.judge_calls, b.judged = {}, tmp_path / "jf.json", False, 0, set()
    with pytest.raises(SystemExit):
        b.judge_free("p", simulate.Resp("a", 0, 0, "x:small"), "faq")


# ------------------------------------------------------------------ harness
def test_harness_same_order_and_decide_before_feedback():
    rows = evalsets.load("dev")
    s1, s2 = simulate.order(rows, "stream", 3), simulate.order(rows, "stream", 3)
    assert [r["id"] for r in s1] == [r["id"] for r in s2] and len(s1) == len(rows)
    log, summ = simulate.run(s1, simulate.mock_decisions(rows, 3), simulate.MockBackend(3),
                             Params.from_config(seed=3, feedback_delay=10), 0.45,
                             {"faq": "small", "extraction": "medium", "reasoning": "large", "fallback": "large"})
    for s in ("always_small", "always_large", "static", "dynamic"):
        assert [r["id"] for r in log if r["strategy"] == s] == [r["id"] for r in s1]
    assert summ["always_small"]["tiers"] == {"small": len(rows)}
    assert summ["always_large"]["tiers"] == {"large": len(rows)}
    assert summ["always_small"]["cost"] < summ["dynamic"]["cost"] < summ["always_large"]["cost"]


def test_shift_scenario_shape():
    rows = evalsets.load("heldout")
    s = simulate.order(rows, "shift", 1)
    src = [r["source"] for r in s]
    i, j = src.index("gsm8k"), len(src) - src[::-1].index("gsm8k")
    assert set(src[:i]) == {"banking77"} and set(src[i:j]) == {"gsm8k"} and set(src[j:]) == {"banking77"}
    assert j - i == 150 and len(s) == 600


def test_tune_refuses_heldout():
    class A:
        set, backend, seed = "heldout", "mock", 1
    with pytest.raises(SystemExit, match="refused"):
        simulate.tune(A())
