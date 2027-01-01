"""The outcome ledger: one JSON line per finished task in DECK_HOME/usage.txt, in GithubMaster's bench row shape
(workshop/bench/usage.txt) so its judges (nextGHM, armsGHM, model_route, tuneGHM) read Deck's rows as they are.

Bench fields: t, repo, arm, model, sheet, q, verdict (RIGHT/WRONG), in, out, cache_read, cache_write, turns,
tool_calls, subagents, compactions, cost_list_usd, plan_used, pieces_sha, stop.
Deck's own fields:
    kind, risk        the task's kind and risk class
    route             {dial: value} every dial's setting for this task
    odds              {dial: probability the chosen value had} (what lets any router be scored on old rows)
    router            {dial: the router that acted}
    forecast          {cost, reply_risk} said before the task ran
    replies           {kind: count} found by deck/sessions/replies.py, raw (re-scored for free when the score changes)
    preventable       calibrated count; RIGHT means it is under 0.5
    blame             {dial: share of the replies charged to it}
    thumbs            Max's 👍/👎 (overrides the verdict)
    meter_before      plan_used when the task began
    text              the task's first words (nearest-task routing)

cost_list_usd: Claude Code's total_cost_usd for a warm worker; for a session, the transcript priced at list
prices (GithubMaster budget.bill prices.json: cache read 0.1x input, 5-minute write 1.25x, 1-hour write 2x).
"""
import hashlib
import json
import os
import pathlib
import re
import time

from deck.base import store

FILE = "usage.txt"
LEGACY = "routes.jsonl"  # the first routing ledger (deck route mark): read as rows too
PRIORS = "route_priors.json"
PRIOR_WEIGHT = 0.1       # a bench exam row counts a tenth of a real task of Max's

# GithubMaster loadout/kits/limit/budget/budget.bill/prices.json (read 2026-11-24): $ per million tokens
WRITE_5M, WRITE_1H = 1.25, 2.0
PRICES = {
    "claude-fable-5-2": (8.0, 40.0, 0.20), "claude-mythos-5-2": (8.0, 40.0, 0.20),
    "claude-opus-5-5": (4.0, 20.0, 0.20), "claude-opus-5": (5.0, 25.0, 0.50), "claude-opus-4-8": (5.0, 25.0, 0.50),
    "claude-sonnet-5-5": (2.0, 10.0, 0.10), "claude-sonnet-5": (2.0, 10.0, 0.20), "claude-sonnet-4-6": (3.0, 15.0, 0.30),
    "claude-haiku-5-5": (0.10, 0.50, 0.01), "claude-haiku-4-5": (1.0, 5.0, 0.10),
}
HAIKU_OVER = (100000, (0.50, 2.50, 0.05))
ALIAS = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5", "fable": "claude-fable-5-2"}


def rate(model: str) -> tuple | None:
    m = ALIAS.get(model, model or "")
    for name, r in PRICES.items():
        if re.fullmatch(re.escape(name) + r"(-\d{8})?(\[[^\]]*\])?", m):
            return r
    return None


def price(model: str, inp: int, out: int, read: int, w5: int, w1: int) -> float:
    r = rate(model)
    if r is None:
        r = PRICES["claude-opus-5-5"]  # an unknown model is priced like the default, never as free
    if (ALIAS.get(model, model) or "").startswith("claude-haiku-5-5") and inp + read + w5 + w1 > HAIKU_OVER[0]:
        r = HAIKU_OVER[1]
    i, o, rd = r
    return (inp * i + out * o + read * rd + w5 * i * WRITE_5M + w1 * i * WRITE_1H) / 1e6


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(b.get("text") or "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def measure(transcript: str, start: int = 0) -> dict:
    """A transcript from line `start`: tokens, list-price cost, turns, tools, subagents, compactions and the
    conversation as [{"who", "text"}] for the reply detector. Each API message id is counted once."""
    out = {"in": 0, "out": 0, "cache_read": 0, "cache_write": 0, "cache_write_1h": 0, "turns": 0, "tool_calls": 0,
           "tools": {}, "subagents": 0, "compactions": 0, "cost_list_usd": 0.0, "models": {}, "turns_list": [],
           "lines": start}
    if not transcript or not os.path.isfile(transcript):
        return out
    seen = {}
    with open(transcript, encoding="utf-8", errors="replace") as f:
        for n, ln in enumerate(f):
            if n < start:
                continue
            out["lines"] = n + 1
            try:
                ev = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(ev, dict):
                continue
            if ev.get("isCompactSummary") or (ev.get("type") == "system" and ev.get("subtype") == "compact_boundary"):
                out["compactions"] += 1
                continue
            msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}
            if ev.get("type") == "user" and not ev.get("isMeta") and not ev.get("isSidechain"):
                txt = _text(msg.get("content"))
                if txt and not (isinstance(msg.get("content"), list) and any(
                        isinstance(b, dict) and b.get("type") == "tool_result" for b in msg["content"])):
                    out["turns_list"].append({"who": "max", "text": txt})
                    out["turns"] += 1
            elif ev.get("type") == "assistant" and not ev.get("isSidechain"):
                for b in msg.get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        name = str(b.get("name") or "")
                        out["tool_calls"] += 1
                        out["tools"][name] = out["tools"].get(name, 0) + 1
                        if name in ("Task", "Agent"):
                            out["subagents"] += 1
                txt = _text(msg.get("content"))
                if txt:
                    if out["turns_list"] and out["turns_list"][-1]["who"] == "claude":
                        out["turns_list"][-1]["text"] = txt  # the turn's last words
                    else:
                        out["turns_list"].append({"who": "claude", "text": txt})
                u = msg.get("usage")
                if isinstance(u, dict):
                    mid = msg.get("id") or f"line{n}"
                    prev = seen.get(mid)
                    if prev is None or int(u.get("output_tokens") or 0) >= prev[1].get("output_tokens", 0):
                        seen[mid] = (str(msg.get("model") or ""), u)
    for model, u in seen.values():
        cc = u.get("cache_creation") if isinstance(u.get("cache_creation"), dict) else {}
        wrote = int(u.get("cache_creation_input_tokens") or 0)
        w1 = int(cc.get("ephemeral_1h_input_tokens") or 0)
        w5 = wrote - w1
        inp, o, rd = int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0), int(u.get("cache_read_input_tokens") or 0)
        usd = price(model, inp, o, rd, w5, w1)
        out["in"] += inp
        out["out"] += o
        out["cache_read"] += rd
        out["cache_write"] += w5
        out["cache_write_1h"] += w1
        out["cost_list_usd"] += usd
        if model:
            out["models"][model] = round(out["models"].get(model, 0) + usd, 6)
    out["cost_list_usd"] = round(out["cost_list_usd"], 6)
    return out


def sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:12]


def write(row: dict) -> dict:
    row.setdefault("t", time.strftime("%Y-%m-%dT%H:%M:%S"))
    row.setdefault("ts", round(time.time(), 1))
    with store.lock("ledger.lock"):
        with open(store.path(FILE), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def _read(name: str) -> list:
    p = store.path(name)
    if not os.path.isfile(p):
        return []
    out = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if isinstance(r, dict):
                out.append(r)
    return out


def rows() -> list:
    """Every outcome: usage.txt plus the first ledger's rows (kind, arm, verdict, cost) in the same shape."""
    old = []
    for r in _read(LEGACY):
        model, _, effort = str(r.get("arm") or "").partition(":")
        route = {"model": model} | ({"effort": effort} if effort else {})
        old.append({"ts": r.get("t", 0), "kind": r.get("kind", "general"), "sheet": "deck:" + str(r.get("kind")),
                    "arm": r.get("arm"), "model": model, "verdict": r.get("verdict"), "route": route,
                    "cost_list_usd": float(r.get("cost") or 0), "by": r.get("by", "max")})
    return old + _read(FILE)


def right(r: dict) -> float:
    """1 when the task needed no preventable reply (Max's thumbs win), else 0; a row with no grade: None."""
    if r.get("thumbs") in ("up", "down"):
        return 1.0 if r["thumbs"] == "up" else 0.0
    v = r.get("verdict")
    return 1.0 if v == "RIGHT" else 0.0 if v == "WRONG" else None


def thumbs(ts: float, up: bool) -> bool:
    """Max's 👍/👎 on one row (by its ts): rewrites only that row's thumbs field."""
    p = store.path(FILE)
    if not os.path.isfile(p):
        return False
    hit = False
    with store.lock("ledger.lock"):
        lines = pathlib.Path(p).read_text(encoding="utf-8").splitlines()
        for i, ln in enumerate(lines):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if abs(float(r.get("ts") or 0) - float(ts)) < 0.05:
                r["thumbs"] = "up" if up else "down"
                lines[i] = json.dumps(r, ensure_ascii=False)
                hit = True
        if hit:
            with open(p + ".tmp", "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            os.replace(p + ".tmp", p)
    return hit


# ---------------- a head start from GithubMaster's bench ----------------

def import_bench(path: str) -> dict:
    """Read GithubMaster's workshop/bench/usage.txt and keep per-model counts as priors (weight PRIOR_WEIGHT):
    {model: {right, wrong, cost_sum, n}}. Never copied into Deck's own ledger."""
    out = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            v, m = r.get("verdict"), str(r.get("model") or "")
            if v not in ("RIGHT", "WRONG") or not m:
                continue
            m = next((k for k, full in ALIAS.items() if m == k or m.startswith(full) or k in m), m)
            a = out.setdefault(m, {"right": 0, "wrong": 0, "cost_sum": 0.0, "n": 0})
            a["right" if v == "RIGHT" else "wrong"] += 1
            a["cost_sum"] += float(r.get("cost_list_usd") or 0) + float(r.get("helpers_usd") or 0)
            a["n"] += 1
    store._write_json(store.path(PRIORS), {"from": path, "weight": PRIOR_WEIGHT, "model": out})
    return out


def priors() -> dict:
    """{dial: {value: (right, wrong, cost_mean)}} already scaled by the prior weight."""
    got = store._read_json(store.path(PRIORS), {}) or {}
    w = float(got.get("weight") or PRIOR_WEIGHT)
    out = {}
    for dial in ("model",):
        for v, a in (got.get(dial) or {}).items():
            n = max(a.get("n", 0), 1)
            out.setdefault(dial, {})[v] = (a["right"] * w, a["wrong"] * w, a["cost_sum"] / n)
    return out
