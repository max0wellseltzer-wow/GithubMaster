"""heartbeat_ledger.py - account for a scheduled job against the time grid it DECLARES.

A job declares its grid: a period (1h, 1d, 15m, 90s), an anchor (any one slot time; default the epoch, so 1h slots
sit on the hour) and an on-time tolerance. From the run records this reports, per job: ticks, on time, late, the
longest on-time streak and EVERY missing slot (interior gaps and trailing slots that are already due), walking the
expected grid once - "missing" and "streak" are the same walk. Impossible states are refused, never counted:
a duplicate tick for one slot, a run before its slot (early), a declared slot off the grid, mixed grids for one job.

Input: a text file, one record per line. Either a bare timestamp (ISO 8601 or epoch seconds/ms) - the run time,
assigned to the latest slot at or before it - or a JSON object with fields you name:
    --run-field note_utc   the time the run happened (required for JSON rows)
    --slot-field bar_utc   the slot the run claims to serve (optional; enables early / off-grid refusals)
    --job-field config     group rows into jobs (optional)
    --period-field tf      per-row declared period (optional; a job whose rows disagree is refused as mixed grid)

    python heartbeat_ledger.py runs.txt --period 1h --tolerance 20m [--anchor 2026-10-09T00:00Z] [--now ISO]
    python heartbeat_ledger.py chain.jsonl --run-field note_utc --slot-field bar_utc --job-field config \
        --period-field timeframe --tolerance 1200 --json
    python heartbeat_ledger.py --selftest

Exit: 0 every slot on time, 1 late or missing slots, 2 refused / bad input. Read-only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


class GridError(ValueError):
    """A state a correct scheduler cannot produce - the whole report is refused."""


def parse_duration(s) -> float:
    if isinstance(s, (int, float)):
        return float(s)
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smhdw]?)\s*", str(s).lower())
    if not m:
        raise ValueError(f"bad duration {s!r} (use 90, 90s, 15m, 1h, 1d, 1w)")
    return float(m.group(1)) * _UNITS[m.group(2) or "s"]


def parse_time(s) -> float:
    """ISO 8601 (Z or offset; naive = UTC) or epoch seconds / milliseconds -> epoch seconds."""
    if isinstance(s, (int, float)):
        v = float(s)
        return v / 1000.0 if v > 1e11 else v
    s = str(s).strip()
    try:
        v = float(s)
        return v / 1000.0 if v > 1e11 else v
    except ValueError:
        pass
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t.timestamp()


def iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ledger(rows, period_s, tolerance_s, now, anchor=0.0):
    """Pure core. rows: dicts with 'run' (epoch s) and optional 'slot', 'job', 'period'.
    Returns one dict per job; raises GridError on duplicate / early / off-grid / mixed grid."""
    if period_s <= 0 or tolerance_s < 0 or tolerance_s >= period_s:
        raise GridError("need period > 0 and 0 <= tolerance < period")
    jobs = {}
    for r in rows:
        jobs.setdefault(r.get("job", "job"), []).append(r)
    out = []
    for name in sorted(jobs):
        rs = jobs[name]
        periods = {r.get("period") for r in rs if r.get("period") is not None}
        if len(periods) > 1:
            raise GridError(f"{name}: rows declare periods {sorted(map(str, periods))}; its grid is ambiguous - "
                            "report each period under its own job name")
        p = parse_duration(periods.pop()) if periods else period_s
        if tolerance_s >= p:
            raise GridError(f"{name}: tolerance {tolerance_s:g}s is not shorter than its period {p:g}s")
        by_slot = {}
        for r in rs:
            if r.get("slot") is not None:
                slot = r["slot"]
                k = (slot - anchor) / p
                if abs(k - round(k)) > 1e-9:
                    raise GridError(f"{name}: slot {iso(slot)} is off the {p:g}s grid anchored at {iso(anchor)}")
                slot = anchor + round(k) * p
            else:
                slot = anchor + ((r["run"] - anchor) // p) * p
            delay = r["run"] - slot
            if delay < 0:
                raise GridError(f"{name}: run at {iso(r['run'])} is before its slot {iso(slot)} (early by "
                                f"{-delay:g}s) - a scheduler cannot serve a slot before it opens")
            if slot in by_slot:
                raise GridError(f"{name}: slot {iso(slot)} ticked twice - audit the record before trusting any figure")
            by_slot[slot] = delay
        first, last = min(by_slot), max(by_slot)
        on_time = streak = longest = walked = 0
        late, missing = [], []
        slot = first
        while slot <= last or slot + tolerance_s < now:      # interior slots, then trailing slots already due
            d = by_slot.get(slot)
            ok = d is not None and d <= tolerance_s
            walked += d is not None
            on_time += ok
            streak = streak + 1 if ok else 0
            longest = max(longest, streak)
            if d is None:
                missing.append(iso(slot))
            elif not ok:
                late.append((iso(slot), d))
            slot += p
        if walked != len(by_slot):                         # cannot happen unless the grid arithmetic is broken
            raise GridError(f"{name}: {len(by_slot) - walked} tick(s) not reached by the grid walk")
        out.append({"job": name, "period_s": p, "first_slot": iso(first), "ticks": len(by_slot),
                    "on_time": on_time, "late": len(late), "late_slots": late,
                    "longest_on_time_streak": longest, "missing": missing})
    return out


def read_rows(path, run_field=None, slot_field=None, job_field=None, period_field=None):
    rows = []
    with open(path, encoding="utf-8", newline="") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip().lstrip("﻿")
            if not line or line.startswith("#"):
                continue
            if line.startswith("{"):
                obj = json.loads(line)
                if not run_field:
                    raise ValueError(f"line {n}: JSON rows need --run-field")
                if run_field not in obj:
                    continue                                 # a different record kind in the same log
                r = {"run": parse_time(obj[run_field])}
                if slot_field and obj.get(slot_field) is not None:
                    r["slot"] = parse_time(obj[slot_field])
                if job_field:
                    r["job"] = str(obj.get(job_field, "job"))
                if period_field and obj.get(period_field) is not None:
                    r["period"] = obj[period_field]
                rows.append(r)
            else:
                rows.append({"run": parse_time(line)})
    return rows


def render(report, tolerance_s, now):
    lines = [f"heartbeat ledger as of {iso(now)}; on time = run <= {tolerance_s:g}s after its slot"]
    for j in report:
        lines.append(f"{j['job']} (every {j['period_s']:g}s): {j['ticks']} ticks since {j['first_slot']}, "
                     f"{j['on_time']} on time, {j['late']} late, longest on-time streak "
                     f"{j['longest_on_time_streak']}, {len(j['missing'])} missing")
        for s in j["missing"]:
            lines.append(f"  MISSING {s}")
        for s, d in j["late_slots"]:
            lines.append(f"  LATE    {s} (+{d:g}s)")
    return "\n".join(lines)


def _selftest() -> int:
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    H = 3600.0
    t0 = parse_time("2026-10-09T00:00:00Z")
    runs = [t0 + 60, t0 + H + 120, t0 + 3 * H + 30, t0 + 4 * H + 1500, t0 + 5 * H + 10, t0 + 6 * H + 20]
    rep = ledger([{"run": r} for r in runs], H, 1200, now=t0 + 6 * H + 100)[0]
    check("counts ticks/on-time/late", (rep["ticks"], rep["on_time"], rep["late"]) == (6, 5, 1))
    check("interior missing slot listed", rep["missing"] == [iso(t0 + 2 * H)])
    check("longest streak broken by gap and late", rep["longest_on_time_streak"] == 2)
    rep = ledger([{"run": r} for r in runs], H, 1200, now=t0 + 9 * H + 1201)[0]
    check("trailing due slots missing (7h,8h,9h due; 9h window closed)",
          rep["missing"][1:] == [iso(t0 + k * H) for k in (7, 8, 9)])
    rep = ledger([{"run": r} for r in runs], H, 1200, now=t0 + 9 * H + 1200)[0]
    check("slot exactly at window close is not yet due", rep["missing"][-1] == iso(t0 + 8 * H))
    edge = ledger([{"run": t0 + 1200}], H, 1200, now=t0 + 1)[0]
    check("delay == tolerance is on time", edge["on_time"] == 1 and edge["late"] == 0)
    edge = ledger([{"run": t0 + 1201}], H, 1200, now=t0 + 1)[0]
    check("delay tolerance+1 is late", edge["late"] == 1)
    for label, rows in [("duplicate", [{"run": t0 + 5}, {"run": t0 + 9}]),
                        ("early", [{"run": t0 - 1, "slot": t0}]),
                        ("off_grid", [{"run": t0 + 100, "slot": t0 + 30}]),
                        ("mixed_grid", [{"run": t0 + 5, "period": "1h"}, {"run": t0 + 86400, "period": "1d"}])]:
        try:
            ledger(rows, H, 1200, now=t0)
            check(f"refuses {label}", False)
        except GridError:
            check(f"refuses {label}", True)
    good = ledger([{"run": t0, "slot": t0}], H, 1200, now=t0)[0]
    check("delay 0 with declared slot is fine (early twin)", good["on_time"] == 1)
    daily = ledger([{"run": t0 + 300, "job": "d", "period": "1d"}, {"run": t0 + 86400 + 300, "job": "d", "period": "1d"},
                    {"run": t0 + 60, "job": "h"}], H, 1200, now=t0 + 86400 + 400)
    check("each job walks its own period", daily[0]["missing"] == [] and daily[0]["ticks"] == 2
          and len(daily[1]["missing"]) == 23)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "c.jsonl"
        p.write_text('{"note":"2026-10-09T00:05:00Z","bar":"2026-10-09T00:00:00Z","cfg":"a"}\r\n'
                     '{"kind":"other"}\r\n{"note":"2026-10-09T01:30:00Z","bar":"2026-10-09T01:00:00Z","cfg":"a"}\r\n',
                     encoding="utf-8")
        rows = read_rows(p, "note", "bar", "cfg")
        rep = ledger(rows, H, 1200, now=t0 + 2 * H)[0]
        check("reads CRLF JSONL, skips other kinds", rep["ticks"] == 2 and rep["late"] == 1)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("records", nargs="?")
    ap.add_argument("--period", default="1h")
    ap.add_argument("--tolerance", default="20m")
    ap.add_argument("--anchor", default="0", help="any slot time (default epoch 0)")
    ap.add_argument("--now", help="ISO time (default: the clock)")
    ap.add_argument("--run-field")
    ap.add_argument("--slot-field")
    ap.add_argument("--job-field")
    ap.add_argument("--period-field")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.records:
        ap.error("records file required")
    try:
        now = parse_time(a.now) if a.now else datetime.now(timezone.utc).timestamp()
        tol = parse_duration(a.tolerance)
        rows = read_rows(a.records, a.run_field, a.slot_field, a.job_field, a.period_field)
        if not rows:
            print("REFUSED: no run records found", file=sys.stderr)
            return 2
        rep = ledger(rows, parse_duration(a.period), tol, now, parse_time(a.anchor))
    except (GridError, ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=1) if a.json else render(rep, tol, now))
    return 1 if any(j["missing"] or j["late"] for j in rep) else 0


if __name__ == "__main__":
    sys.exit(main())
