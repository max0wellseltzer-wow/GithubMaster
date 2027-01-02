"""Fuse: one breaker in front of every paid Claude call Deck starts, shared by all of them and every process.

Today's lesson: a teacher loop started a small `claude -p` about every 3 seconds and made 14 calls before it was seen.
Each launch site had its own cap (teacher: 12 an hour), and a cap per site and per process cannot see a loop that
spans sites or restarts. A household fuse does not ask which appliance: it trips on the current through the line.

    admit(kind)  -> ""  the call may start (and is logged), or the reason it may not (the fuse is blown).

It blows, and stays blown until Max resets it (`deck fuse reset`), on any of:
  beat   the last BEAT_N launches came on a steady beat (intervals within BEAT_CV of their mean, mean under
         BEAT_MAX_S): machines repeat on a clock, people and real work do not. Catches a 3 s loop at its 5th call.
  burst  more than BURST_N launches in BURST_S seconds.
  hour   more than HOUR_N launches in an hour, whatever kind and whatever they cost.
Every launch and every trip is one line in DECK_HOME/fuse.jsonl (append-only, so processes share it without a lock).
"""
import json
import os
import statistics
import time

from deck.base import store

LOG, TRIP = "fuse.jsonl", "fuse.trip"
BEAT_N, BEAT_CV, BEAT_MAX_S = 5, 0.15, 120.0
BURST_N, BURST_S = 6, 60.0
HOUR_N = 30
TAIL = 400


def _rows() -> list:
    try:
        with open(store.path(LOG), encoding="utf-8") as f:
            lines = f.readlines()[-TAIL:]
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


def _add(row: dict) -> None:
    with open(store.path(LOG), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def blown() -> dict:
    """The trip record ({at, why, kind}) while the fuse is blown, else {}."""
    try:
        with open(store.path(TRIP), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def verdict(times: list, now: float) -> str:
    """Why a launch at `now`, after launches at `times`, blows the fuse ("" when it may go). Pure: tests feed clocks."""
    ts = sorted(t for t in times if t <= now) + [now]
    if sum(1 for t in ts if now - t <= BURST_S) > BURST_N:
        return f"burst: {BURST_N + 1}+ launches inside {BURST_S:.0f} s"
    if sum(1 for t in ts if now - t <= 3600) > HOUR_N:
        return f"hour: more than {HOUR_N} launches in an hour"
    if len(ts) >= BEAT_N:
        gaps = [b - a for a, b in zip(ts[-BEAT_N:], ts[-BEAT_N + 1:])]
        mean = statistics.fmean(gaps)
        if 0 < mean <= BEAT_MAX_S and statistics.pstdev(gaps) <= BEAT_CV * mean:
            return f"beat: {BEAT_N} launches {mean:.1f} s apart, steady as a clock (a loop, not work)"
    return ""


def admit(kind: str, now: float | None = None) -> str:
    """"" and the launch is logged, or why it may not start. DECK_FUSE=off skips it (tests of other things)."""
    if os.environ.get("DECK_FUSE") == "off":
        return ""
    trip = blown()
    if trip:
        return f"the fuse is blown ({trip.get('why')}, {trip.get('at_text')}); the user resets it with `deck fuse reset`"
    now = time.time() if now is None else now
    why = verdict([r["ts"] for r in _rows() if r.get("type") == "launch"], now)
    if why:
        rec = {"at": now, "at_text": time.strftime("%H:%M:%S", time.localtime(now)), "why": why, "kind": kind}
        store._write_json(store.path(TRIP), rec)
        _add({"type": "trip", "ts": now, **rec})
        from deck.base import errlog
        errlog.note("fuse", RuntimeError(f"blown by {kind}: {why}"))
        return f"the fuse blew ({why}); no paid call starts until the user runs `deck fuse reset`"
    _add({"type": "launch", "ts": now, "kind": kind, "pid": os.getpid()})
    return ""


def reset() -> dict:
    trip = blown()
    try:
        os.remove(store.path(TRIP))
    except OSError:
        pass
    if trip:
        _add({"type": "reset", "ts": time.time(), "was": trip.get("why")})
    return trip


def report(hours: float = 24.0) -> str:
    rows = [r for r in _rows() if r.get("ts", 0) >= time.time() - hours * 3600]
    kinds = {}
    for r in rows:
        if r.get("type") == "launch":
            kinds[r.get("kind", "?")] = kinds.get(r.get("kind", "?"), 0) + 1
    trip = blown()
    head = (f"fuse: BLOWN at {trip.get('at_text')} by {trip.get('kind')}: {trip.get('why')}. The user: deck fuse reset"
            if trip else "fuse: closed (paid calls may start)")
    body = ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())) or "none"
    trips = sum(1 for r in rows if r.get("type") == "trip")
    return f"{head}\n  launches in {hours:g} h: {body}; trips: {trips}\n  blows on: steady beat of {BEAT_N}, " \
           f"over {BURST_N} in {BURST_S:.0f} s, over {HOUR_N} an hour"


def main(a: list) -> int:
    if a[:1] == ["reset"]:
        from deck.base import extras
        if extras._max_only("fuse reset"):
            return 2
        was = reset()
        print(f"fuse reset (was: {was.get('why')})" if was else "fuse: was not blown")
        return 0
    print(report())
    return 1 if blown() else 0
