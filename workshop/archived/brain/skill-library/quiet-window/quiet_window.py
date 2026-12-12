"""quiet_window.py - may a heavy job run N minutes NOW without colliding with the scheduler's next firing?

Declare the scheduler's firings as EVERY@OFFSET (UTC, epoch-aligned: "1h@0m" = on the hour, "1d@4h" = 04:00 daily,
"15m@2m" = :02 :17 :32 :47), how long a firing keeps the machine busy (--busy) and a guard before it (--guard). Each
firing is a blackout [fire - guard, fire + busy). A heavy job asks for N minutes:
  GO     [now, now+N) touches no blackout (and no unexpired lock)       exit 0
  DEFER  wait W: the earliest start that fits, and the firing in the way  exit 3
  NEVER  N minutes never fit between firings                             exit 4
EVERY decision is appended to --log (JSONL), so starved jobs and deferral totals can be read back with `report`.
With --lock FILE, `acquire` also takes an exclusive lock until now+N (created with O_EXCL; an expired lock is
replaced) and other askers treat an unexpired lock as a blackout; `release` drops it if you own it.

    python quiet_window.py ask     --minutes 30 --fire 1h@0m --busy 20m --guard 2m --log quiet.jsonl [--job NAME] [--now ISO]
    python quiet_window.py acquire --minutes 30 --fire 1h@0m --busy 20m --lock quiet.lock --log quiet.jsonl --job cache
    python quiet_window.py release --lock quiet.lock --job cache
    python quiet_window.py report  --log quiet.jsonl
    python quiet_window.py --selftest
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


def dur(s) -> float:
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smhdw]?)\s*", str(s).lower())
    if not m:
        raise ValueError(f"bad duration {s!r}")
    return float(m.group(1)) * _UNITS[m.group(2) or "m"]          # bare numbers are minutes here


def parse_fire(spec: str):
    every, _, off = spec.partition("@")
    e, o = dur(every), dur(off or "0")
    if e <= 0:
        raise ValueError(f"bad firing {spec!r}")
    return e, o % e


def ts(s) -> float:
    try:
        return float(s)
    except ValueError:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def iso(t: float) -> str:
    return datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def blackouts(fires, busy, guard, lo, hi, extra=()):
    """All blackout intervals (start, end, fire_time) intersecting [lo, hi)."""
    out = list(extra)
    for every, off in fires:
        k = math.floor((lo - off - busy) / every)
        while True:
            f = off + k * every
            if f - guard >= hi:
                break
            if f + busy > lo:
                out.append((f - guard, f + busy, f))
            k += 1
    return sorted(out)


def decide(now, minutes, fires, busy, guard, lock_until=None):
    """Pure core -> dict(decision, start, wait_s, blocker)."""
    n = minutes * 60.0
    if n <= 0:
        raise ValueError("minutes must be > 0")
    extra = [(now, lock_until, None)] if lock_until and lock_until > now else []
    horizon = now + 2 * max(e for e, _ in fires) + n + (lock_until - now if extra else 0)
    t, blocker = now, None
    while t <= horizon:
        hit = [b for b in blackouts(fires, busy, guard, t, t + n, extra) if b[0] < t + n and b[1] > t]
        if not hit:
            return {"decision": "GO" if t == now else "DEFER", "start": t, "wait_s": t - now,
                    "blocker": None if blocker is None else (iso(blocker) if blocker else "lock")}
        if blocker is None:
            blocker = hit[0][2] if hit[0][2] is not None else 0
        t = max(b[1] for b in hit)
    return {"decision": "NEVER", "start": None, "wait_s": None,
            "blocker": f"{minutes:g} min never fits between firings (busy {busy / 60:g} min, guard {guard / 60:g} min)"}


def read_lock(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def take_lock(path, job, until) -> bool:
    p = Path(path)
    try:
        fd = os.open(str(p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"job": job, "until": until, "until_utc": iso(until)}, fh)
    return True


def log(path, rec):
    if path:
        with open(path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")


def report(path):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    per = {}
    for r in rows:
        j = per.setdefault(r.get("job", "?"), {"GO": 0, "DEFER": 0, "NEVER": 0, "wait_s": 0.0})
        j[r["decision"]] = j.get(r["decision"], 0) + 1
        j["wait_s"] += r.get("wait_s") or 0
    return per


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    H = 3600.0
    t0 = ts("2026-10-16T10:00:00Z")
    hourly = [parse_fire("1h@0m")]
    d = decide(t0 + 30 * 60, 20, hourly, 20 * 60, 2 * 60)
    check("GO when the window ends before the guard", d["decision"] == "GO")
    d = decide(t0 + 30 * 60, 30, hourly, 20 * 60, 2 * 60)
    check("DEFER when the window reaches into the guard", d["decision"] == "DEFER"
          and d["start"] == t0 + H + 20 * 60 and d["blocker"] == iso(t0 + H))
    d = decide(t0 + 38 * 60, 20, hourly, 20 * 60, 2 * 60)
    check("window ending exactly at guard start is GO", d["decision"] == "GO")
    d = decide(t0 + 5 * 60, 10, hourly, 20 * 60, 0)
    check("inside a busy firing -> DEFER to its end", d["decision"] == "DEFER" and d["wait_s"] == 15 * 60)
    d = decide(t0 + 30 * 60, 45, hourly, 20 * 60, 2 * 60)
    check("NEVER when N exceeds every gap", d["decision"] == "NEVER")
    two = [parse_fire("1h@0m"), parse_fire("1h@30m")]
    d = decide(t0 + 21 * 60, 10, two, 5 * 60, 0)
    check("second schedule blocks too", d["decision"] == "DEFER" and d["start"] == t0 + 35 * 60)
    check("daily offset parse", parse_fire("1d@4h") == (86400.0, 14400.0))
    d = decide(t0 + 30 * 60, 5, hourly, 20 * 60, 2 * 60, lock_until=t0 + 40 * 60)
    check("unexpired lock defers to its expiry", d["decision"] == "DEFER" and d["start"] == t0 + 40 * 60
          and d["blocker"] == "lock")
    d = decide(t0 + 30 * 60, 5, hourly, 20 * 60, 2 * 60, lock_until=t0 + 29 * 60)
    check("expired lock is ignored", d["decision"] == "GO")
    with tempfile.TemporaryDirectory() as td:
        lg, lk = Path(td) / "q.jsonl", Path(td) / "q.lock"
        base = ["--fire", "1h@0m", "--busy", "20", "--guard", "2", "--log", str(lg)]
        r1 = main(["ask", "--minutes", "30", "--job", "a", "--now", iso(t0 + 30 * 60)] + base)
        r2 = main(["acquire", "--minutes", "10", "--job", "b", "--lock", str(lk), "--now", iso(t0 + 30 * 60)] + base)
        r3 = main(["acquire", "--minutes", "5", "--job", "c", "--lock", str(lk), "--now", iso(t0 + 31 * 60)] + base)
        r4 = main(["release", "--lock", str(lk), "--job", "c"])
        r5 = main(["release", "--lock", str(lk), "--job", "b"])
        check("exit codes DEFER/GO/DEFER-by-lock", (r1, r2, r3) == (3, 0, 3))
        check("release refuses a non-owner, frees for owner", r4 == 5 and r5 == 0 and not lk.exists())
        per = report(lg)
        check("every decision logged incl. deferrals", per["a"]["DEFER"] == 1 and per["b"]["GO"] == 1
              and per["c"]["DEFER"] == 1 and per["a"]["wait_s"] == 50 * 60)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    if argv is None and "--selftest" in sys.argv[1:]:
        return _selftest()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["ask", "acquire", "release", "report"])
    ap.add_argument("--minutes", type=float)
    ap.add_argument("--fire", action="append", default=[])
    ap.add_argument("--busy", default="0")
    ap.add_argument("--guard", default="0")
    ap.add_argument("--log")
    ap.add_argument("--lock")
    ap.add_argument("--job", default="job")
    ap.add_argument("--now")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "report":
            for job, j in sorted(report(a.log).items()):
                print(f"{job}: GO {j['GO']}  DEFER {j['DEFER']}  NEVER {j['NEVER']}  total wait {j['wait_s'] / 60:.1f} min")
            return 0
        if a.cmd == "release":
            cur = read_lock(a.lock)
            if not cur:
                print("no lock held")
                return 0
            if cur.get("job") != a.job:
                print(f"REFUSED: lock held by {cur.get('job')!r}, not {a.job!r}", file=sys.stderr)
                return 5
            Path(a.lock).unlink()
            print(f"released {a.lock}")
            return 0
        if not a.fire or not a.minutes:
            ap.error("--fire and --minutes are required")
        now = ts(a.now) if a.now else datetime.now(timezone.utc).timestamp()
        fires = [parse_fire(f) for f in a.fire]
        cur = read_lock(a.lock) if a.lock else None
        until = cur.get("until") if cur else None
        d = decide(now, a.minutes, fires, dur(a.busy), dur(a.guard), until)
        if a.cmd == "acquire" and d["decision"] == "GO":
            if cur and until is not None and until <= now:
                Path(a.lock).unlink(missing_ok=True)                # expired: replace
            if not take_lock(a.lock, a.job, now + a.minutes * 60):
                d = {"decision": "DEFER", "start": None, "wait_s": 0, "blocker": "lock taken concurrently"}
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    rec = {"at": iso(now), "job": a.job, "cmd": a.cmd, "minutes": a.minutes, "decision": d["decision"],
           "wait_s": d["wait_s"], "start": iso(d["start"]) if d["start"] else None, "blocker": d["blocker"]}
    log(a.log, rec)
    msg = {"GO": f"GO {a.minutes:g} min from {rec['at']}",
           "DEFER": f"DEFER {(d['wait_s'] or 0) / 60:.1f} min -> start {rec['start']} (blocked by {d['blocker']})",
           "NEVER": f"NEVER {d['blocker']}"}[d["decision"]]
    print(msg)
    return {"GO": 0, "DEFER": 3, "NEVER": 4}[d["decision"]]


if __name__ == "__main__":
    sys.exit(main())
