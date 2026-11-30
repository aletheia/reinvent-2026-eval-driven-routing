"""Local web UI for the router v3 replay.

    uv run python web/server.py            # from demo/, opens http://127.0.0.1:8780

Recorded mode (the default) replays the frozen router v3 over the cached held-out Luna, Sonnet and Opus answers.
It reuses router_replay.py, so every aggregate is checked against the committed
data/<ds>/heldout_<ds>.result.v3.json before it is served. In this mode nothing imports boto3, reads credentials or
calls a model: cost is $0.

Live mode is opt-in from the browser (see live.py): the user arms it with a session spend cap, and each request
then calls Amazon Bedrock. State-changing endpoints exist only under /api/live/, need a per-process token that only
the served page carries, and check the Host and Origin headers. The server binds to 127.0.0.1 only.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import random
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
DEMO = HERE.parent
STATIC = HERE / "static"
sys.path.insert(0, str(DEMO))
sys.path.insert(0, str(HERE))

import live  # noqa: E402  (stdlib only at import time; boto3 is loaded lazily when live mode is used)
import router_replay as rr  # noqa: E402

DATA = rr.DATA
LABELS = dict(rr.DATASETS)
SOURCES = ("gold", "judge")
ARMS = rr.ARMS
TOKEN = secrets.token_urlsafe(24)  # per process; only the page this process serves carries it
SHUFFLE_SEED = 20261202  # fixed, so the replay order is the same on every run
CLIP_TEXT = 700
CLIP_REF = 240

_cache: dict = {}
_lock = threading.Lock()


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def _clip(value, n: int) -> tuple[str, bool]:
    s = "" if value is None else str(value)
    return (s[:n], True) if len(s) > n else (s, False)


def _clip_mid(value, head: int = 400, tail: int = 500) -> tuple[str, bool]:
    """Keep the start and the end of a long prompt: the instruction is at the start, the item at the end."""
    s = "" if value is None else str(value)
    if len(s) <= head + tail:
        return s, False
    return s[:head] + "\n[... middle of the prompt omitted ...]\n" + s[-tail:], True


def _result(ds: str) -> dict:
    return _load(DATA / ds / f"heldout_{ds}.result.v3.json")


def _frozen(ds: str) -> dict:
    return _load(DATA / f"frozen_router.{ds}.router_v3.json")


def build_overview() -> dict:
    """Arms, dial and verification facts. Everything comes from committed files."""
    audit = _load(DATA / "summary" / "judge_audit_v3.json")
    arms_by_ds, datasets = {}, []
    lam = None
    for ds, label in rr.DATASETS:
        res, frozen = _result(ds), _frozen(ds)
        lam = lam or frozen["router"]["lambda_usd_per_1000_answers_per_point"]
        arms_by_ds[ds] = res["arms"]
        datasets.append(
            {
                "id": ds,
                "label": label,
                "n": res["n"],
                "arms": res["arms"],
                "router_sha256": frozen["router_config_sha256"],
                "frozen_at": frozen["frozen_at"],
                "judge_poor": bool(audit[ds]["flag_poor"]),
                "categories": list(frozen["router"]["dev_evidence"]["gold"]),
            }
        )
    pooled = {}
    for arm in ARMS:
        pooled[arm] = {
            "accuracy": sum(a[arm]["pass_rate"] for a in arms_by_ds.values()) / len(arms_by_ds),
            "usd": sum(a[arm]["answers_usd"] for a in arms_by_ds.values()),
            "p50_ms_mean": sum(a[arm]["p50_ms"] for a in arms_by_ds.values()) / len(arms_by_ds),
        }
    return {
        "datasets": datasets,
        "n_items": sum(d["n"] for d in datasets),
        "pooled_arms": pooled,
        "points": list(rr.POINTS),
        "lambdas": lam,
    }


def build_curve(source: str) -> dict:
    """One entry per dial position: the nine verified per-dataset rows plus pooled totals."""
    out = {}
    for point in rr.POINTS:
        res = rr.replay("v3", source, (point,))  # raises SystemExit if a row disagrees with the committed result
        rows = []
        for r in res["rows"]:
            stored = _result(r["dataset"])
            got = stored["points"][f"{source}.{point}"]
            arms = stored["arms"]
            rows.append(
                {
                    "dataset": r["dataset"],
                    "label": r["label"],
                    "n": r["n"],
                    "accuracy": r["accuracy"],
                    "routed_usd": r["routed_usd"],
                    "p50_ms": got["p50_ms"],
                    "wilson95": got["wilson95"],
                    "mix": {"luna": r["luna"], "sonnet": r["sonnet"], "opus": r["opus"]},
                    "cost_saved_pct_vs_opus": r["cost_saved_pct"],
                    "arms": {a: {"accuracy": arms[a]["pass_rate"], "usd": arms[a]["answers_usd"]} for a in ARMS},
                }
            )
        k = len(rows)
        pooled = {
            "accuracy": sum(x["accuracy"] for x in rows) / k,
            "usd": sum(x["routed_usd"] for x in rows),
            "mix": {m: sum(x["mix"][m] for x in rows) for m in ARMS},
        }
        opus_acc = sum(x["arms"]["opus"]["accuracy"] for x in rows) / k
        opus_usd = sum(x["arms"]["opus"]["usd"] for x in rows)
        sonnet_acc = sum(x["arms"]["sonnet"]["accuracy"] for x in rows) / k
        sonnet_usd = sum(x["arms"]["sonnet"]["usd"] for x in rows)
        pooled["points_below_opus"] = 100 * (opus_acc - pooled["accuracy"])
        pooled["cost_saved_vs_opus_pct"] = 100 * (opus_usd - pooled["usd"]) / opus_usd
        pooled["points_vs_sonnet"] = 100 * (pooled["accuracy"] - sonnet_acc)
        pooled["cost_vs_sonnet_pct"] = 100 * (pooled["usd"] - sonnet_usd) / sonnet_usd
        out[point] = {"lambda": res["lambdas"][point], "rows": rows, "pooled": pooled}
    return out


class Rule:
    """The frozen v3 rule for one dataset, source and dial position."""

    def __init__(self, ds: str, source: str, point: str):
        router = _frozen(ds)["router"]
        self.lam = router["lambda_usd_per_1000_answers_per_point"][point]
        block = router["routers"][source][point]
        self.policy, self.dataset_choice = block["policy"], block["dataset_level_choice"]
        self.evidence = router["dev_evidence"][source]

    def scores(self, cat: str) -> dict:
        e = self.evidence[cat]
        s = {"luna": 0.0}
        for m in ("sonnet", "opus"):
            s[m] = e[f"dq_{m}"] - (0.0 if self.lam is None else 1000.0 * e[f"dc_{m}_usd"] / self.lam)
        return s

    def pick(self, cat: str) -> tuple[str, str, dict | None, int | None]:
        """(model, reason, per-model scores, dev items in the category). Same decision as router_replay."""
        ev = self.evidence.get(cat)
        if ev is None:
            return "opus", "unknown_category", None, None
        if ev["n"] < 5:
            return self.dataset_choice, "thin_category", self.scores(cat), ev["n"]
        return self.policy[cat], "rule", self.scores(cat), ev["n"]


def build_items(ds: str, source: str, point: str) -> dict:
    rule = Rule(ds, source, point)
    dec = rr.decisions(ds, rr.criteria_round(ds))
    ans = rr.answers(ds)
    rows = {r["id"]: r for r in rr.evalsets.load(f"heldout_{ds}")}
    ids = rr.heldout_ids(ds)
    random.Random(SHUFFLE_SEED).shuffle(ids)
    items = []
    for i in ids:
        d = dec[i]
        cat = d["pred"]
        arm, why, scores, dev_n = rule.pick(cat)
        row = rows[i]
        prompt, p_cut = _clip_mid(row.get("prompt"))
        ref, _ = _clip(row.get("expected"), CLIP_REF)
        answers = {}
        for a in ARMS:
            rec = ans[a][i]
            text, t_cut = _clip(rec.get("text"), CLIP_TEXT)
            answers[a] = {"pass": bool(rec["pass"]), "usd": float(rec["cost_usd"]), "ms": float(rec["latency_ms"]),
                          "text": text, "cut": t_cut}
        items.append({
            "id": i, "subset": row.get("subset") or row.get("label") or "", "prompt": prompt, "prompt_cut": p_cut,
            "reference": ref, "metric": row.get("metric", ""), "category": cat, "confidence": d.get("conf"),
            "chosen": arm, "why": why, "scores": scores, "category_dev_n": dev_n, "answers": answers,
        })
    return {"dataset": ds, "label": LABELS[ds], "source": source, "point": point, "lambda": rule.lam,
            "dataset_level_choice": rule.dataset_choice, "policy": rule.policy, "n": len(items), "items": items}


def cached(key, fn):
    with _lock:
        if key not in _cache:
            _cache[key] = fn()
        return _cache[key]


def route(path: str, q: dict):
    def one(name, allowed):
        v = (q.get(name) or [""])[0]
        if v not in allowed:
            raise ValueError(f"bad {name}")
        return v

    if path == "/api/overview":
        return cached(("overview",), build_overview)
    if path == "/api/curve":
        src = one("source", SOURCES)
        return cached(("curve", src), lambda: build_curve(src))
    if path == "/api/live/status":
        return live.status()
    if path == "/api/items":
        ds = one("ds", LABELS)
        src = one("source", SOURCES)
        pt = one("point", rr.POINTS)
        return cached(("items", ds, src, pt), lambda: build_items(ds, src, pt))
    return None


def _enum(body: dict, name: str, allowed) -> str:
    v = body.get(name)
    if not isinstance(v, str) or v not in allowed:
        raise ValueError(f"bad {name}")
    return v


def _heldout_rows(ds: str) -> dict:
    return cached(("rows", ds), lambda: {r["id"]: r for r in rr.evalsets.load(f"heldout_{ds}")})


def _resolve(body: dict) -> dict:
    """Decide which model a request goes to. Free: uses recorded decisions, the local Decider, or a chosen category."""
    ds = _enum(body, "ds", LABELS)
    source = _enum(body, "source", SOURCES)
    point = _enum(body, "point", rr.POINTS)
    mode = _enum(body, "mode", ("item", "custom"))
    rule = Rule(ds, source, point)
    row, confidence = None, None
    if mode == "item":
        rid = body.get("id")
        rows = _heldout_rows(ds)
        if not isinstance(rid, str) or rid not in rows:
            raise ValueError("bad id")
        row, prompt = rows[rid], rows[rid]["prompt"]
        d = rr.decisions(ds, rr.criteria_round(ds))[rid]
        category, confidence, how = d["pred"], d.get("conf"), "recorded"
    else:
        prompt = body.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > live.MAX_PROMPT_CHARS:
            raise ValueError(f"the request must be 1 to {live.MAX_PROMPT_CHARS} characters")
        prompt = prompt.strip()
        category = body.get("category") or None
        if category:
            if category not in rule.evidence:
                raise ValueError("bad category")
            how = "manual"
        else:
            try:
                c = live.classify(ds, prompt)
            except live.Refused as e:
                return {"need_category": True, "categories": list(rule.evidence), "reason": str(e)}
            category, confidence, how = c["category"], c["confidence"], "decider"
    arm, why, scores, dev_n = rule.pick(category)
    return {"ds": ds, "source": source, "point": point, "mode": mode, "prompt": prompt, "row": row, "rule": rule,
            "category": category, "confidence": confidence, "how": how, "chosen": arm, "why": why, "scores": scores,
            "dev_n": dev_n}


def _decision_view(r: dict) -> dict:
    return {k: r[k] for k in ("category", "confidence", "how", "chosen", "why", "scores", "dev_n")} | {
        "lambda": r["rule"].lam, "categories": list(r["rule"].evidence)}


def live_api(path: str, body: dict):
    if path == "/api/live/check":
        return live.check_credentials()
    if path == "/api/live/arm":
        return live.arm(body.get("cap"), body.get("confirm") is True)
    if path == "/api/live/profile":
        return live.select_profile(body.get("profile") if isinstance(body.get("profile"), str) else "")
    if path == "/api/live/disarm":
        return live.disarm()
    if path in ("/api/live/route", "/api/live/run"):
        r = _resolve(body)
        if r.get("need_category"):
            return r
        view = _decision_view(r)
        arms = [r["chosen"]] + (["opus"] if body.get("compare_opus") is True and r["chosen"] != "opus" else [])
        if path == "/api/live/route":
            try:
                worst = {a: live.worst_usd(r["ds"], a, r["prompt"]) for a in dict.fromkeys(arms + ["opus"])}
            except live.Refused:
                worst = None
            return {**view, "worst_usd": worst}
        return {**view, **live.run(r["ds"], arms, r["prompt"], r["row"])}
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "RoutingDemo/1.0"
    MAX_BODY = 64 * 1024

    def _hosts(self) -> set:
        port = self.server.server_address[1]
        return {f"127.0.0.1:{port}", f"localhost:{port}"}

    def _host_ok(self) -> bool:
        return (self.headers.get("Host") or "") in self._hosts()  # defeats DNS rebinding

    def _post_trusted(self) -> bool:
        origin = self.headers.get("Origin")
        if origin is not None and origin not in {f"http://{h}" for h in self._hosts()}:
            return False
        tok = self.headers.get("X-Demo-Token") or ""
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        return self._host_ok() and ctype == "application/json" and secrets.compare_digest(tok, TOKEN)

    def log_message(self, fmt, *args):  # quiet by default
        if self.server.verbose:  # type: ignore[attr-defined]
            super().log_message(fmt, *args)

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, b"forbidden", "text/plain")
        url = urlparse(self.path)
        if url.path.startswith("/api/"):
            try:
                payload = route(url.path, parse_qs(url.query))
            except ValueError as e:
                return self._send(400, json.dumps({"error": str(e)}).encode(), "application/json")
            except SystemExit as e:  # a replay row disagreed with the committed result
                return self._send(500, json.dumps({"error": str(e)}).encode(), "application/json")
            if payload is None:
                return self._send(404, b'{"error":"not found"}', "application/json")
            return self._send(200, json.dumps(payload).encode(), "application/json")
        name = "index.html" if url.path in ("", "/") else url.path.lstrip("/")
        f = (STATIC / name).resolve()
        if STATIC not in f.parents or not f.is_file():
            return self._send(404, b"not found", "text/plain")
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        data = f.read_bytes()
        if f.name == "index.html":  # only a page served by this process carries the token
            data = data.replace(b"__DEMO_TOKEN__", TOKEN.encode())
        self._send(200, data, ctype)

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def do_POST(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/live/"):
            return self._send(405, b"read-only", "text/plain")
        if not self._post_trusted():
            return self._json(403, {"error": "forbidden"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 <= n <= self.MAX_BODY:
                return self._json(413, {"error": "request too large"})
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("body must be a JSON object")
            out = live_api(path, body)
        except (ValueError, json.JSONDecodeError) as e:
            return self._json(400, {"error": str(e)})
        except live.Refused as e:
            return self._json(409, {"error": str(e)})
        except SystemExit as e:
            return self._json(409, {"error": str(e) or "refused"})
        except Exception as e:  # noqa: BLE001
            print(f"live api error: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
            return self._json(500, {"error": "internal error; see the server log"})
        if out is None:
            return self._json(404, {"error": "not found"})
        self._json(200, out)

    do_PUT = do_DELETE = do_PATCH = lambda self: self._send(405, b"read-only", "text/plain")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=8780)
    ap.add_argument("--no-open", action="store_true", help="do not open a browser tab")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args(argv)
    # Build and verify everything before serving, so a broken checkout fails here and not in the browser.
    cached(("overview",), build_overview)
    for s in SOURCES:
        cached(("curve", s), lambda s=s: build_curve(s))
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    srv.verbose = a.verbose  # type: ignore[attr-defined]
    url = f"http://127.0.0.1:{a.port}/"
    print(f"Routing demo at {url}\nRecorded mode costs $0 and makes no model calls. Live mode stays off until you arm it in the browser.\nCtrl-C to stop.", flush=True)
    if not a.no_open:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
