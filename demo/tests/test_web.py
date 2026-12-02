"""The web replay UI: aggregates reconcile with the committed results, inputs are validated, GET only."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from routing_demo.web import server as web_server


@pytest.fixture(scope="module")
def web():
    return web_server


def test_overview_covers_nine_datasets(web):
    ov = web.build_overview()
    assert len(ov["datasets"]) == 9
    assert ov["n_items"] == sum(d["n"] for d in ov["datasets"])
    assert set(ov["pooled_arms"]) == {"luna", "sonnet", "opus"}
    assert ov["pooled_arms"]["luna"]["usd"] < ov["pooled_arms"]["sonnet"]["usd"] < ov["pooled_arms"]["opus"]["usd"]


@pytest.mark.parametrize("source", ["gold", "judge"])
def test_curve_has_every_dial_position(web, source):
    curve = web.build_curve(source)  # replay raises SystemExit if a row disagrees with the committed result
    assert list(curve) == ["L50", "L60", "L70", "L80", "L86"]
    for point in curve.values():
        assert len(point["rows"]) == 9
        assert sum(point["pooled"]["mix"].values()) == sum(r["n"] for r in point["rows"])


def test_items_reconcile_with_the_curve(web):
    items = web.build_items("banking77", "gold", "L50")
    row = next(r for r in web.build_curve("gold")["L50"]["rows"] if r["dataset"] == "banking77")
    chosen = [it["answers"][it["chosen"]] for it in items["items"]]
    assert items["n"] == row["n"]
    assert sum(c["pass"] for c in chosen) / len(chosen) == pytest.approx(row["accuracy"])
    assert sum(c["usd"] for c in chosen) == pytest.approx(row["routed_usd"])


def test_rule_scores_pick_the_chosen_model(web):
    for it in web.build_items("banking77", "gold", "L50")["items"]:
        if it["why"] == "rule":
            best = max(it["scores"].values())
            assert it["scores"][it["chosen"]] == pytest.approx(best)


def test_route_rejects_unknown_parameters(web):
    for query in ({"ds": ["../etc"], "source": ["gold"], "point": ["L50"]},
                  {"ds": ["arc"], "source": ["x"], "point": ["L50"]},
                  {"ds": ["arc"], "source": ["gold"], "point": ["L99"]}):
        with pytest.raises(ValueError):
            web.route("/api/items", query)


def test_http_is_read_only_and_confined_to_static(web):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    srv.verbose = False
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert b"Eval-driven LLM routing" in urllib.request.urlopen(base + "/").read()
        assert json.load(urllib.request.urlopen(base + "/api/overview"))["n_items"] > 0
        for path, code in (("/../server.py", 404), ("/api/curve?source=nope", 400)):
            with pytest.raises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(base + path)
            assert e.value.code == code
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(urllib.request.Request(base + "/api/overview", data=b"{}", method="POST"))
        assert e.value.code == 405
    finally:
        srv.shutdown()


def test_frozen_policies_equal_the_rule_for_every_dataset_point_and_source(web):
    """argmax of (dq - 1000*dc/lambda) over Luna, Sonnet, Opus reproduces all 440 frozen category choices."""
    rr = web.rr
    checked = 0
    for ds, _ in rr.DATASETS:
        router = web._frozen(ds)["router"]
        for source in web.SOURCES:
            for point in rr.POINTS:
                lam = router["lambda_usd_per_1000_answers_per_point"][point]
                block = router["routers"][source][point]
                for cat, ev in router["dev_evidence"][source].items():
                    score = {"luna": 0.0}
                    for m in ("sonnet", "opus"):
                        score[m] = ev[f"dq_{m}"] - (0.0 if lam is None else 1000.0 * ev[f"dc_{m}_usd"] / lam)
                    best = max(score.values())
                    pick = next(m for m in rr.ARMS if abs(score[m] - best) < 1e-12)  # ties go to the cheaper model
                    want = block["policy"][cat] if ev["n"] >= 5 else block["dataset_level_choice"]
                    assert pick == want, (ds, source, point, cat)
                    checked += 1
    assert checked == 440


def test_items_expose_what_the_decider_is_given_and_returns(web):
    """The schema section explains the Decider from these fields: its inputs (criteria, question) and its per-category scores."""
    for router in ("v1", "v2", "v3"):
        d = web.build_items("banking77", "gold", "L50", router)
        dec = d["decider"]
        assert dec["question"] and dec["criteria"] and dec["criteria_sha256"]
        for it in d["items"]:
            assert it["category"] in dec["criteria"]                  # the label is one of the frozen categories
            if router == "v1":
                assert it["probs"] is None                            # the v1 routed run recorded only label and confidence
            else:
                assert set(it["probs"]) == set(dec["criteria"])
                assert max(it["probs"], key=it["probs"].get) == it["category"]
    assert web.build_items("banking77", "gold", "L50", "static")["decider"] is None   # static has no Decider


def test_board_drawings_are_served_by_whitelisted_name_only(web):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    srv.verbose = False
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        r = urllib.request.urlopen(base + "/board/a6-v3.svg")
        assert r.headers["Content-Type"].startswith("image/svg+xml") and b"<svg" in r.read(2000)
        for path in ("/board/board-plan.svg", "/board/../README.md", "/board/%2e%2e/README.md", "/board/"):
            with pytest.raises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(base + path)
            assert e.value.code == 404
    finally:
        srv.shutdown()


def test_page_has_the_schema_section_for_every_selectable_version(web):
    html = (web.STATIC / "index.html").read_text()
    for el in ("boardimg", "flow", "fplay", "fmsg"):
        assert f'id="{el}"' in html
    boards = {s["router"]: s["boards"] for s in web.talk.STEPS if s["router"]}  # each router step opens its drawing from the Overview
    for router, name in (("static", "a2-static"), ("v1", "a4-v1"), ("v2", "a5-v2"), ("v3", "a6-v3")):
        assert name in boards[router] and f"{name}.svg" in web.BOARD_FILES


# ---- live mode: no real Bedrock call is ever made here; `live.run` is replaced by a stub ----

@pytest.fixture()
def server(web):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    srv.verbose = False
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", srv.server_address[1]
    srv.shutdown()


def _post(base, path, body, token=None, host=None, origin=None, ctype="application/json"):
    headers = {"Content-Type": ctype}
    if token is not None:
        headers["X-Demo-Token"] = token
    if host:
        headers["Host"] = host
    if origin:
        headers["Origin"] = origin
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def test_page_carries_a_token_and_live_posts_need_it(web, server):
    base, port = server
    html = urllib.request.urlopen(base + "/").read().decode()
    assert web.TOKEN in html and "__DEMO_TOKEN__" not in html
    body = {"ds": "banking77", "source": "gold", "point": "L70", "mode": "custom", "prompt": "I lost my card", "category": ""}
    assert _post(base, "/api/live/route", body)[0] == 403                                   # no token
    assert _post(base, "/api/live/route", body, token="wrong")[0] == 403                    # wrong token
    assert _post(base, "/api/live/route", body, token=web.TOKEN, ctype="text/plain")[0] == 403
    assert _post(base, "/api/live/route", body, token=web.TOKEN, origin="http://evil.example")[0] == 403
    assert _post(base, "/api/live/route", body, token=web.TOKEN, host="evil.example")[0] == 403  # DNS rebinding


def test_live_posts_validate_input_and_refuse_without_arming(web, server, monkeypatch):
    base, _ = server
    calls = []
    monkeypatch.setattr(web.live, "run", lambda *a, **k: calls.append(a) or {"results": [], "session": {}})
    ok = {"ds": "banking77", "source": "gold", "point": "L70", "mode": "custom", "prompt": "x", "category": "not-a-category"}
    assert _post(base, "/api/live/route", ok, token=web.TOKEN)[0] == 400                    # unknown category
    assert _post(base, "/api/live/route", {**ok, "ds": "nope", "category": ""}, token=web.TOKEN)[0] == 400
    assert _post(base, "/api/live/route", {**ok, "prompt": "", "category": ""}, token=web.TOKEN)[0] == 400
    assert _post(base, "/api/live/route", {**ok, "mode": "item", "id": "nope"}, token=web.TOKEN)[0] == 400
    assert _post(base, "/api/live/nothing", {}, token=web.TOKEN)[0] == 404
    assert not calls


def test_live_run_uses_the_rule_pick_and_the_full_prompt(web, server, monkeypatch):
    base, _ = server
    seen = {}

    def fake_run(ds, arms, prompt, row=None):
        seen.update(ds=ds, arms=arms, prompt=prompt, row=row)
        return {"results": [], "worst_usd": 0.0, "session": {"spent": 0, "cap": 1, "calls": 0}}

    monkeypatch.setattr(web.live, "run", fake_run)
    monkeypatch.setattr(web.live, "worst_usd", lambda *a, **k: 0.01)
    ds, source, point = "banking77", "gold", "L70"
    rid = next(iter(web._heldout_rows(ds)))
    status, out = _post(base, "/api/live/run", {"ds": ds, "source": source, "point": point, "mode": "item", "id": rid,
                                               "compare_opus": True}, token=web.TOKEN)
    assert status == 200
    rule = web.Rule(ds, source, point)
    assert out["chosen"] == rule.pick(out["category"])[0]
    assert seen["arms"][0] == out["chosen"] and (seen["arms"] == [out["chosen"]] or seen["arms"][-1] == "opus")
    assert seen["prompt"] == web._heldout_rows(ds)[rid]["prompt"]                            # full prompt, not the clipped display
    assert seen["row"]["id"] == rid


def test_live_status_never_leaks_the_token_or_account(web, server):
    base, _ = server
    txt = urllib.request.urlopen(base + "/api/live/status").read().decode()
    assert web.TOKEN not in txt
    assert json.loads(txt)["armed"] is False


def test_arm_requires_confirmation_and_a_sane_cap(web, server, monkeypatch):
    base, _ = server
    monkeypatch.setattr(web.live, "check_credentials", lambda: {"ok": True})
    for body in ({"cap": 1.0}, {"cap": 1.0, "confirm": False}, {"cap": -1, "confirm": True}, {"cap": 10**6, "confirm": True}, {"confirm": True}):
        status, _ = _post(base, "/api/live/arm", body, token=web.TOKEN)
        assert status in (400, 409), body
    assert web.live.status()["armed"] is False


def test_profile_is_typed_validated_and_never_requires_the_authors_profile(web, server, monkeypatch):
    base, _ = server
    m = web.live._models()
    monkeypatch.delenv("DEMO_AWS_PROFILE", raising=False)
    monkeypatch.setitem(m.CONFIG, "aws_profile", "no-such-profile-on-this-machine")
    assert m.aws_profile() is None                                   # falls back to the default credential chain
    monkeypatch.setenv("DEMO_AWS_PROFILE", "my-sso")
    assert m.aws_profile() == "my-sso"
    monkeypatch.setenv("DEMO_AWS_PROFILE", m.DEFAULT_CHAIN)
    assert m.aws_profile() is None
    assert _post(base, "/api/live/profile", {"profile": "bad profile; rm -rf"}, token=web.TOKEN)[0] == 409
    assert _post(base, "/api/live/profile", {"profile": "x" * 200}, token=web.TOKEN)[0] == 409
    assert _post(base, "/api/live/profile", {"profile": "team-dev.1"}, token=web.TOKEN)[1]["profile"] == "team-dev.1"
    assert _post(base, "/api/live/profile", {"profile": ""}, token=web.TOKEN)[1]["profile"] == m.DEFAULT_CHAIN


def test_v3plus_api_shape_and_determinism(web):
    q = {"ds": ["clinc"], "source": ["gold"], "point": ["L70"], "scenario": ["shift"], "tol": ["5"], "err": ["0"]}
    a = web.route("/api/v3plus", q)
    assert a["n"] > 0 and a["windows"][-1]["end"] == a["n"] and sum(w["n"] for w in a["windows"]) == a["n"]
    assert set(a["totals"]) == {"v3", "plus", "opus"}
    assert set(a["windows"][0]["acc"]) == {"v3", "plus", "opus"}
    assert all(m["from"] != m["to"] for m in a["moves"])
    assert {c["category"] for c in a["by_category"]} == set(a["start"])
    assert any("Not a held-out result" in x for x in a["notes"])
    b = web.v3plus_sim.simulate("clinc", "gold", "L70", "shift", 5, 0)  # not through the cache
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_v3plus_steady_stays_close_to_v3(web):
    for ds in ("banking77", "clinc"):
        a = web.v3plus_sim.simulate(ds, "gold", "L70", "steady", 5, 0)
        assert abs(a["totals"]["plus"]["acc"] - a["totals"]["v3"]["acc"]) < 0.05


@pytest.mark.parametrize("bad", [{"ds": ["nope"]}, {"scenario": ["x"]}, {"tol": ["4"]}, {"err": ["5"]}, {"tol": [""]}, {"source": ["x"]}, {"point": ["L99"]}])
def test_v3plus_rejects_bad_parameters(web, bad):
    q = {"ds": ["clinc"], "source": ["gold"], "point": ["L70"], "scenario": ["shift"], "tol": ["5"], "err": ["0"], **bad}
    with pytest.raises(ValueError):
        web.route("/api/v3plus", q)


def test_v3plus_over_http_is_400_for_bad_input(web):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    srv.verbose = False
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    good = "/api/v3plus?ds=clinc&source=gold&point=L70&scenario=steady&tol=5&err=0"
    try:
        assert json.load(urllib.request.urlopen(base + good))["scenario"] == "steady"
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + good.replace("tol=5", "tol=7"))
        assert e.value.code == 400
    finally:
        srv.shutdown()


def test_talk_steps_follow_the_talk_and_boards_are_served(web):
    t = web.route("/api/talk", {})
    assert [s["id"] for s in t["steps"]] == ["baseline", "static", "v1", "v2", "v3", "cascade", "loop", "scoreboard"]
    served = {b + ".svg" for b in web.talk.BOARDS}
    assert served == web.BOARD_FILES
    for s in t["steps"]:
        assert s["boards"] and all(b in web.talk.BOARDS for b in s["boards"]) and s["tolerance"] and s["parts"]
        assert all(k in t["figures"] for k in s["live"]) or not t["figures"]
    assert any("not a held-out result" in c or "never a held-out result" in c for c in t["caveats"])


def test_online_run_is_the_recorded_run_and_says_what_it_is_not(web):
    o = web.route("/api/online", {})
    assert o["available"] and {r["online"] for r in o["routers"]} == {"cascade_online", "v3_online"}
    for r in o["routers"]:
        assert r["judge_usd"] > 0 and r["answers_usd"] + r["judge_usd"] == pytest.approx(r["online_row"]["usd"], rel=1e-3)
    assert any("not the ladder simulation" in x for x in o["notes"])


def test_cascade_replay_is_the_recorded_run_with_each_escalation(web):
    from collections import Counter
    d = web.route("/api/cascade", {"ds": ["mmlupro"]})
    assert d["available"] and d["n"] == 300
    assert Counter(i["final"] for i in d["items"]) == {"luna": 193, "sonnet": 56, "opus": 51}  # the cascade mix on MMLU-Pro in the deck
    for it in d["items"]:
        arms = [s["arm"] for s in it["steps"]]
        assert arms == ["luna", "sonnet", "opus"][: len(arms)] and it["final"] == arms[-1]  # upward only, and the last tier answered
        for s in it["steps"][:-1]:
            assert s["reason"] != "released"  # every tier before the last escalated
