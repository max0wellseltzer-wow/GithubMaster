"""The model picks the route: only when code is unsure, and only when it pays (Max's Q12 + R8).

A cheap model (haiku) is asked for a task's route when the acting router's P(best) is under 60% and either
- Max turned "model picks route" on in the Deck window, or
- all of these hold: the call's expected cost is under 10% of the expected saving, the weekly meter is under 70%,
  and today's model routing has cost under $0.50.
The call runs in the background (never on a hook's path); its pick routes the next task of that kind, and every
call's cost is shown in the window.

Every pick is also a lesson. The apprentice (autotrade experiments/apprentice.py Router) copies the picks by
nearest task and routes on its own above a confidence bar chosen from its audited answers (choose_bar: the lowest
bar whose answers above it agree with the teacher at PRECISION or better); every AUDIT_EVERY-th answer is checked
against the teacher, and an apprentice whose audited agreement falls under PRECISION is demoted. Model calls
should fall over time; the window charts them.
"""
import json
import os
import subprocess
import threading
import time

from deck.sessions import dials, learn
from deck.base import store

FILE = "teacher.jsonl"
CALL_USD = 0.004        # a haiku call of this size at list price (prompt ~2k tokens, answer ~100)
DAY_CAP = 0.50
PRECISION = 0.80
AUDIT_EVERY = 5
MIN_AUDITS = 5
UNSURE = 0.60
ASKS = ["model", "effort", "start", "handoff", "subagent_model", "startup_load", "check", "reply_len"]


def rows() -> list:
    p = store.path(FILE)
    if not os.path.isfile(p):
        return []
    out = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def _add(row: dict) -> None:
    with open(store.path(FILE), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def spent_today(rs: list | None = None) -> float:
    day = time.strftime("%Y-%m-%d")
    return round(sum(float(r.get("cost") or 0) for r in (rows() if rs is None else rs)
                     if r.get("type") == "call" and time.strftime("%Y-%m-%d", time.localtime(r.get("ts", 0))) == day), 4)


def allowed(p_best: float, switch_on: bool, saving_usd: float) -> tuple:
    """(ask?, why)."""
    if p_best >= UNSURE:
        return False, f"code router sure enough (P(best) {p_best:.0%})"
    if switch_on:
        return True, "The user's switch is on and code is unsure"
    if spent_today() >= DAY_CAP:
        return False, "today's model routing reached $0.50"
    if CALL_USD >= 0.10 * saving_usd:
        return False, f"a call (${CALL_USD}) is not under 10% of the expected saving (${saving_usd:.4f})"
    return True, "code is unsure and the call pays"


def prompt(text: str, kind: str, risk: str, evidence: dict) -> str:
    lines = [f"{HEAD} Kind: {kind}. Risk: {risk}.", f"Task: {text[:600]}",
             "Goal: the user should not have to correct, repeat or clarify; among equally safe choices, the cheapest.",
             "Options and what past tasks of this kind showed (value: no-reply rate, mean $):"]
    for d in ASKS:
        ev = evidence.get(d) or {}
        lines.append(f"- {d}: " + ", ".join(
            f"{v}" + (f" ({ev[v][0]:.0%}, ${ev[v][1]:.3f})" if v in ev else "") for v in dials.options(d)))
    lines.append('Answer with one JSON object only, e.g. {"model": "sonnet", "effort": "medium"}.')
    return "\n".join(lines)


def _run(text: str) -> dict:
    """claude -p on haiku: {"pick": {...}, "cost": usd}. Patched in tests; DECK_NO_LAUNCH runs nothing."""
    if os.environ.get("DECK_NO_LAUNCH"):
        return {}
    from deck.brace import fuse
    if fuse.admit("teacher"):
        return {}
    try:
        # the child is a Claude session too: its own hooks must not route it, or it asks a teacher of its own
        env = {**os.environ, CHILD: "1", "DECK_NO_LAUNCH": "1", "DECK_NO_AUTOSTART": "1"}
        p = subprocess.run(["claude", "-p", "--model", "haiku", "--output-format", "json", "--max-turns", "1", text],
                           capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120, stdin=subprocess.DEVNULL, env=env)
        res = json.loads(p.stdout or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}
    raw = str(res.get("result") or "")
    if res.get("is_error"):  # e.g. "Claude Code isn't signed in inside this container": no pick, and asking again won't help
        return {"error": (raw or str(res.get("terminal_reason") or "error"))[:200]}
    a, b = raw.find("{"), raw.rfind("}")
    try:
        pick = json.loads(raw[a:b + 1]) if a >= 0 else {}
    except ValueError:
        pick = {}
    return {"pick": {d: v for d, v in pick.items() if d in dials.D and v in dials.options(d)},
            "cost": float(res.get("total_cost_usd") or 0)}


HEAD = "Pick settings for one Claude Code task."
CHILD = "DECK_TEACHER_CHILD"
HOUR_CAP = 12  # calls an hour, whatever they cost: a loop that records $0 a call is still stopped
DOWN_FOR = 3600  # after claude answered with an error (not signed in, API down), no call for this long
_busy = threading.Lock()


def refuse(text: str) -> str:
    """Why no call may start now ("" when one may): never for an empty task, a teacher's own prompt (its child
    session's hooks see it), inside a child, while one runs, or past HOUR_CAP calls in the last hour."""
    if not text.strip():
        return "no task text"
    if text.lstrip().startswith(HEAD) or os.environ.get(CHILD):
        return "a teacher's own session"
    if _busy.locked():
        return "a call is running"
    down = down_now()
    if down:
        return down
    hour = time.time() - 3600
    if sum(1 for r in rows() if r.get("type") == "call" and r.get("ts", 0) > hour) >= HOUR_CAP:
        return f"{HOUR_CAP} calls in the last hour"
    return ""


def down_now(rs: list | None = None, now: float | None = None) -> str:
    """Why the teacher is down ("" when it is not): claude answered the last call with an error under DOWN_FOR ago."""
    now = time.time() if now is None else now
    last = next((r for r in reversed(rows() if rs is None else rs) if r.get("type") in ("call", "down")), None)
    if not last or last["type"] != "down" or now - last.get("ts", 0) >= DOWN_FOR:
        return ""
    return f"claude could not answer {int((now - last['ts']) / 60)} min ago ({last.get('why', '')[:80]}); next try after {DOWN_FOR // 60} min"


def ask(text: str, kind: str, risk: str, evidence: dict, why: str, audit_of: dict | None = None, wait: bool = False):
    """Ask in the background. Records {type: call, pick, cost} (and an audit row when checking the apprentice)."""
    if refuse(text):
        return None

    def go():
        if not _busy.acquire(blocking=False):
            return
        try:
            got = _run(prompt(text, kind, risk, evidence))
        finally:
            _busy.release()
        if not got:
            return
        if got.get("error"):
            _add({"type": "down", "ts": round(time.time(), 1), "why": got["error"]})
            return
        _add({"type": "call", "ts": round(time.time(), 1), "text": text[:300], "kind": kind,
              "pick": got.get("pick") or {}, "cost": got.get("cost", 0), "why": why})
        if audit_of:
            for d, v in audit_of.items():
                if d in (got.get("pick") or {}):
                    _add({"type": "audit", "ts": round(time.time(), 1), "dial": d, "agree": got["pick"][d] == v,
                          "conf": audit_of.get("_conf", {}).get(d, 0)})

    th = threading.Thread(target=go, daemon=True)
    th.start()
    if wait:
        th.join()
    return th


def labels(dial: str, rs: list | None = None) -> list:
    return [(r.get("text", ""), r.get("kind", ""), r["pick"][dial]) for r in (rows() if rs is None else rs)
            if r.get("type") == "call" and dial in (r.get("pick") or {})]


def choose_bar(audits: list) -> float | None:
    """The lowest confidence bar whose audited answers above it agree at PRECISION or better (apprentice.py
    choose_bar). None: no bar works yet."""
    if len(audits) < MIN_AUDITS:
        return None
    for bar in (0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        above = [a for a in audits if a.get("conf", 0) >= bar]
        if len(above) >= MIN_AUDITS and sum(a["agree"] for a in above) / len(above) >= PRECISION:
            return bar
    return None


def status(dial: str, rs: list | None = None) -> dict:
    rs = rows() if rs is None else rs
    au = [r for r in rs if r.get("type") == "audit" and r.get("dial") == dial]
    prec = sum(a["agree"] for a in au) / len(au) if au else None
    bar = choose_bar(au)
    return {"labels": len(labels(dial, rs)), "audits": len(au), "precision": prec, "bar": bar,
            "demoted": bool(au) and len(au) >= MIN_AUDITS and prec is not None and prec < PRECISION}


def apprentice_pick(ctx: dict, rs: list | None = None) -> object | None:
    """The teacher's pick for the nearest past task, when confident enough; else None (the caller's fallback).
    With Max's switch on, the bar is 0 (the teacher's lessons act directly)."""
    rs = rows() if rs is None else rs
    d = ctx["dial"]
    labs = labels(d, rs)
    if not labs:
        return None
    me = learn.words(ctx.get("text", ""))
    scored = sorted(((len(me & learn.words(t)) / len(me) if me else 0.0) + (0.2 if k == ctx.get("kind") else 0.0), v)
                    for t, k, v in labs)[::-1][:3]
    if not scored:
        return None
    top = scored[0][1]
    conf = scored[0][0] * sum(1 for _, v in scored if v == top) / len(scored)
    ctx.setdefault("_conf", {})[d] = round(conf, 3)
    st = status(d, rs)
    switch = bool(ctx.get("model_picks"))
    if st["demoted"] and not switch:
        return None
    bar = 0.0 if switch else st["bar"]
    if bar is None or conf < bar:
        return None
    return top


def hand_over(kind: str, text: str = "", wait: bool = False):
    """The Deck window's "hand to model" button: the teacher picks this kind's route now; its picks become pins
    (Max unpins to let code learn again). The call's cost is recorded like every call."""
    from deck.sessions import meta

    def go():
        got = _run(prompt(text or f"a typical {kind} task", kind, "normal", {}))
        if not got:
            return
        if got.get("error"):
            _add({"type": "down", "ts": round(time.time(), 1), "why": got["error"]})
            return
        _add({"type": "call", "ts": round(time.time(), 1), "text": text[:300], "kind": kind,
              "pick": got.get("pick") or {}, "cost": got.get("cost", 0), "why": "The user handed the row to the model"})
        s = meta.state()
        for d, v in (got.get("pick") or {}).items():
            s["pins"][f"{kind}|{d}"] = v
        meta.save(s)

    th = threading.Thread(target=go, daemon=True)
    th.start()
    if wait:
        th.join()
    return th
