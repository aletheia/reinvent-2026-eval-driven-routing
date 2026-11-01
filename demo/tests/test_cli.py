import json

import pytest

import cli


def _args(*extra):
    return cli.parser().parse_args(["run", "--no-color", *extra])


def test_list_configs_runs(capsys):
    cli.main(["list"])
    out = capsys.readouterr().out
    assert "no-nova" in out and "old-nova" in out


def test_replay_matches_no_nova_numbers_on_full_dev():
    res = cli.run(_args("--config", "no-nova", "--limit", "360"))
    ref = json.loads(cli.NO_NOVA.read_text())["configs"]["a_per_type_luna_oos"]["rules"]
    for rule in cli.RULES:
        assert abs(res["summary"]["rules"][rule]["q"] - ref[rule]["quality"]) < 1e-9
    assert abs(res["summary"]["cost_360"] - ref["sol"]["cost"]) < 1e-9
    assert res["spent"] == 0.0


def test_no_nova_never_routes_to_nova_and_misroutes_go_to_luna():
    res = cli.run(_args("--config", "no-nova", "--limit", "360"))
    assert all("nova" not in x["cell"] for x in res["items"])
    mis = [x for x in res["items"] if x["slice"] == "faq" and x["pred"] == "out_of_scope"]
    assert len(mis) == 42 and {x["cell"] for x in mis} == {"gpt-6-luna:none"}


def test_replay_is_deterministic_and_stratified():
    a = cli.run(_args("--limit", "8", "--seed", "7"))
    b = cli.run(_args("--limit", "8", "--seed", "7"))
    assert [x["id"] for x in a["items"]] == [x["id"] for x in b["items"]]
    assert sorted(x["slice"] for x in a["items"]) == sorted(list(cli.TYPES) * 2)


@pytest.mark.parametrize("extra", [[], ["--confirm-paid"], ["--max-spend", "1"], ["--max-spend", "0", "--confirm-paid"]])
def test_live_refuses_without_both_flags(extra, monkeypatch):
    monkeypatch.setattr(cli, "live_answer", lambda *a, **k: pytest.fail("paid call attempted"))
    with pytest.raises(SystemExit):
        cli.run(_args("--live", *extra))


def test_heldout_guard():
    with pytest.raises(SystemExit):
        cli._dev_only(cli.ROOT / "data" / "benchmark.heldout_v1.json")


def test_export_writes_svg_html_cast(tmp_path):
    stem = tmp_path / "demo"
    cli.run(_args("--limit", "4", "--export", str(stem)))
    assert stem.with_suffix(".svg").read_text().startswith("<svg")
    assert "<html" in stem.with_suffix(".html").read_text().lower()
    lines = stem.with_suffix(".cast").read_text().splitlines()
    assert json.loads(lines[0])["version"] == 2 and len(lines) > 5
