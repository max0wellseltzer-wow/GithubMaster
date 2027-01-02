"""Guards borrowed from other fields, all by code, all off until Max turns them on.

circuit breaker  (microservices) a string whose last N runs all failed is OPEN: a session's `deck run` of it is
                 refused with the last log, instead of burning turns re-running something broken. After
                 circuit_cool_min (30) it is half-open: one try goes through. A pass closes it; Max's runs always go.
                 Config: "circuit_after": N (0 or absent = off).
flaky            (CI) strings whose runs flip between pass and fail: their result says little about the change.
protect          (tripwires, CODEOWNERS) globs no session may write, whatever its task's paths say. Config "protect".
"""
import calendar
import os
import time

from deck.base import core, store

COOL_MIN = 30


def _run_time(r: dict) -> float:
    """When a run began. Its id says so in the local time of the computer it ran on (YYYYmmdd-HHMMSSmmm-name), so the
    record holds it in UTC too. An older Deck's has only when it was recorded, in UTC (t): its id is of another zone when
    it is not of the hour before that as it reads here, and then the zone is what is left between them. An hour alone is
    taken for a zone only where the record names its host, as every run's own does."""
    if r.get("start"):
        return core.utc_secs(r["start"])
    try:
        at = time.strptime(str(r.get("id", ""))[:15], "%Y%m%d-%H%M%S")
        here = time.mktime(at)
    except (ValueError, OverflowError):
        return 0.0
    began = core.utc_secs(r.get("t")) - float(r.get("secs") or 0)
    if began <= 0 or -60 <= began - here < (3540 if r.get("host") else 3660):
        return here
    late = (began + 60 - calendar.timegm(at)) % 900 - 60  # zones are whole quarters of an hour apart
    there = began - late
    return there if -14 * 3600 <= calendar.timegm(at) - there <= 14 * 3600 else here


def run_order(r: dict) -> tuple:
    """Sorts runs by when they began, whatever computer they ran on, below the second too."""
    return _run_time(r), str(r.get("id", ""))[15:18]


def runs_of(s: dict, name: str) -> list:
    return [r for r in s.get("runs", []) if r.get("string") == name]


def circuit(s: dict, name: str, after: int | None = None, now: float | None = None) -> dict:
    """{"state": closed|open|half-open, "fails": n, "log": last failing log}."""
    after = int(store.config().get("circuit_after", 0) or 0) if after is None else after
    rs = runs_of(s, name)
    fails = 0
    for r in reversed(rs):
        if r.get("ok"):
            break
        fails += 1
    close = int(store.config().get("circuit_close_after", 1) or 1)
    if after and fails == 0 and close > 1:  # hysteresis: once open, it closes only after `close` passes in a row
        streak, run, was_open = 0, 0, False
        for r in rs:
            if r.get("ok"):
                streak += 1
                if was_open and streak >= close:
                    was_open = False
                run = 0
            else:
                run, streak = run + 1, 0
                was_open = was_open or run >= after
        if was_open:
            return {"state": "half-open", "fails": 0, "passes": streak, "log": "",
                    "cool_left_min": 0, "closes_after": close}
    if not after or fails < after:
        return {"state": "closed", "fails": fails}
    last = rs[-1]
    cool = float(store.config().get("circuit_cool_min", COOL_MIN)) * 60
    age = (now or time.time()) - _run_time(last)
    return {"state": "half-open" if _run_time(last) and age >= cool else "open", "fails": fails,
            "log": last.get("log", ""), "cool_left_min": max(0, round((cool - age) / 60))}


def tripped(name: str) -> str:
    """Why a session's run of `name` is refused now ('' = it may run)."""
    c = circuit(core.state(), name)
    if c["state"] != "open":
        return ""
    return (f"circuit open: {name} failed its last {c['fails']} runs (log {c['log']}). Read the log and fix the cause "
            f"instead of re-running; one try is let through in {c['cool_left_min']} min, the user's runs always go.")


def flaky(s: dict, least: int = 3) -> list:
    """(name, runs, fail share, flip share, verdict) per string with enough runs, worst first."""
    out = []
    names = sorted({r.get("string") for r in s.get("runs", []) if r.get("string")})
    for n in names:
        oks = [bool(r.get("ok")) for r in runs_of(s, n)]
        if len(oks) < least:
            continue
        flips = sum(a != b for a, b in zip(oks, oks[1:])) / (len(oks) - 1)
        fail = oks.count(False) / len(oks)
        verdict = ("broken" if not any(oks[-3:]) else "flaky" if flips >= 0.3 and 0 < fail < 1
                   else "steady" if fail == 0 else "mostly ok" if fail < 0.2 else "shaky")
        out.append((n, len(oks), round(fail, 2), round(flips, 2), verdict))
    rank = {"broken": 0, "flaky": 1, "shaky": 2, "mostly ok": 3, "steady": 4}
    return sorted(out, key=lambda x: (rank[x[4]], -x[3]))


def protected(paths: list, cwd: str = "") -> str:
    """The protect glob that one of these paths matches ('' = none)."""
    globs = store.config().get("protect") or []
    if not globs:
        return ""
    for p in paths:
        if not p or p.startswith("("):
            continue
        for g in globs:
            if core.in_scope({"paths": [g]}, p, cwd or os.getcwd()):
                return g
            if p.endswith("/"):  # a folder that goes takes what is protected in it along (hooks.writes)
                rel = os.path.relpath(p, cwd or os.getcwd()).replace("\\", "/")
                if rel == "." or g.replace("\\", "/").startswith((rel + "/", p)):
                    return g
    return ""
