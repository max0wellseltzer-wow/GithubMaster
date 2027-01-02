"""turnmeter: a session that has used as many tool calls as most past sessions needed is told to wrap up.

What it removes: the long tail of turns a session spends past the point where it should have finished or asked
(polishing, re-checking, wandering). Each tool call is a model turn, and turns are most of the cost.

How: tool calls (post_tool + post_fail) are counted per session. The budget is config "lace_turnmeter": {"budget": N},
else the 75th percentile of the call counts of finished sessions this brace recorded (lace/turnmeter.json, written at
session end), else 80 while fewer than 5 sessions are on record. At the budget the model is told once to finish the
step it is on or say why it needs more; at twice the budget Max is told once.

Source: a dynamic turn cap at the p75 of past turn counts cut cost 13-24% at about the same solve rate
(arXiv 2510.16786).

Escape: nothing is refused; the model may say why more is needed and go on. Max can set the budget or switch it off.
Risk: a big task legitimately needs more calls than most; it gets one nudge and Max one note.
"""
import glob
import math
import os
import time

from . import common, path, setting

NAME = "turnmeter"
ABOUT = "tool calls counted per session; at the p75 of past sessions the model is told to finish up"
HIST = "turnmeter.json"
FALLBACK = 80
MIN_HIST = 5


def p75(xs: list) -> int:
    xs = sorted(int(x) for x in xs)
    return xs[max(0, math.ceil(0.75 * len(xs)) - 1)] if xs else 0


def _history() -> list:
    d = common.load(HIST, {})
    h = d.get("history") if isinstance(d, dict) else None
    return h if isinstance(h, list) else []


def budget() -> tuple:
    """(budget, where it came from)."""
    b = setting(NAME, "budget", None)
    try:
        if b is not None and int(b) > 0:
            return int(b), "the budget the user set"
    except (TypeError, ValueError):
        pass
    h = [r.get("n", 0) for r in _history() if isinstance(r, dict)]
    if len(h) >= MIN_HIST:
        return max(1, p75(h)), "the p75 of past sessions"
    return FALLBACK, "the default budget"


def _count(ev):
    s = common.sess_load(ev.sid, NAME)
    s["n"] = s.get("n", 0) + 1
    if "b" not in s:  # fixed for the session at its first call: one history read per session
        s["b"], s["why"] = budget()
    if setting(NAME, "budget", None) is not None:
        s["b"], s["why"] = budget()
    n, b = s["n"], s["b"]
    out = {}
    if n >= b and not s.get("told"):
        s["told"] = True
        out["context"] = (f"deck turnmeter: turn budget reached ({n} calls, {s['why']}). Finish the step you are on, "
                          "or say why more is needed.")
    if n >= 2 * b and not s.get("warned"):
        s["warned"] = True
        out["message"] = f"deck turnmeter: session {ev.sid[:8]} is at {n} tool calls, twice the budget of {b}."
    common.sess_save(ev.sid, NAME, s)
    return out or None


def post_tool(ev):
    return _count(ev)


def post_fail(ev):
    return _count(ev)


def end(ev):
    s = common.sess_load(ev.sid, NAME)
    if not s.get("n") or s.get("ended"):
        return None
    d = common.load(HIST, {})
    d = d if isinstance(d, dict) else {}
    h = [r for r in (d.get("history") or []) if isinstance(r, dict)]
    h.append({"sid": ev.sid[:12], "n": s["n"], "t": round(time.time())})
    d["history"] = h[-500:]
    common.save(HIST, d)
    s["ended"] = True
    common.sess_save(ev.sid, NAME, s)
    return None


def cli(args: list) -> int:
    b, why = budget()
    h = _history()
    print(f"budget {b} calls ({why}); {len(h)} finished sessions on record ({path(HIST)})")
    live = []
    for p in glob.glob(os.path.join(glob.escape(os.path.dirname(path("sess", "x"))), f"*.{NAME}.json")):
        d = common.load(os.path.relpath(p, os.path.dirname(path("x"))), {})
        if isinstance(d, dict) and d.get("n") and not d.get("ended"):
            live.append((os.path.getmtime(p), os.path.basename(p).split(".")[0], d))
    for _, sid, d in sorted(live, reverse=True)[:10]:
        print(f"  session {sid[:8]}: {d['n']} calls of {d.get('b', b)}")
    if not live:
        print("  no sessions counting now")
    return 0
