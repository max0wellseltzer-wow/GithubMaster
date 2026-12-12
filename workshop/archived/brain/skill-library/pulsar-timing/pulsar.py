"""pulsar - time a scheduled job the way radio astronomers time a pulsar (backs the pulsar-timing skill).

A pulsar ticks with near-perfect regularity, so its timing RESIDUALS (observed arrival minus the arrival a fitted
period predicts) reveal anything that disturbs it: a missed pulse, a glitch (a sudden phase jump that persists),
slow drift (a period that is slightly wrong). A nightly job is the same object. Given its run timestamps:

  period     fitted by least squares on integer cycle numbers (or the nominal period you pass)
  missed     gaps of about n periods -> n-1 missed ticks, with the dates they should have happened
  glitches   residual level shifts that persist (a job moved to a new time and stayed there)
  drift      residual slope per cycle (the schedule creeping later or earlier)
  jitter     spread of residuals once the above are removed
  stopped    now - last run > period + tolerance -> the job has gone silent (STOPPED)

    from pulsar import timing
    timing(timestamps, now=None, period=None, tol=0.25)    # epoch seconds or datetimes
    python pulsar.py runs.txt [--period 86400]             # one ISO timestamp or epoch per line
    python pulsar.py --selftest
"""
from __future__ import annotations

import math
import random
import statistics
import sys
from datetime import datetime, timezone


def _sec(t):
    if isinstance(t, datetime):
        return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()
    return float(t)


def timing(timestamps, now=None, period=None, tol=0.25) -> dict:
    ts = sorted(_sec(t) for t in timestamps)
    if len(ts) < 3:
        raise ValueError("need at least 3 run timestamps to time a schedule")
    diffs = [b - a for a, b in zip(ts, ts[1:])]
    if any(d <= 0 for d in diffs):
        raise ValueError("duplicate timestamps - deduplicate runs first")
    P = float(period) if period else statistics.median(diffs)
    cycles = [0]
    for d in diffs:
        cycles.append(cycles[-1] + max(1, round(d / P)))
    if not period:                                  # refine P by least squares on (cycle, time)
        mc, mt = statistics.fmean(cycles), statistics.fmean(ts)
        sxx = sum((c - mc) ** 2 for c in cycles)
        P = sum((c - mc) * (t - mt) for c, t in zip(cycles, ts)) / sxx if sxx else P
        cycles = [0]
        for d in diffs:
            cycles.append(cycles[-1] + max(1, round(d / P)))
    t0 = statistics.fmean(t - c * P for c, t in zip(cycles, ts))
    resid = [t - (t0 + c * P) for c, t in zip(cycles, ts)]
    missed = []
    for (c0, a), (c1, _) in zip(zip(cycles, ts), zip(cycles[1:], ts[1:])):
        for k in range(1, c1 - c0):
            missed.append(t0 + (c0 + k) * P)
    # drift: least-squares slope of residuals per cycle
    mc, mr = statistics.fmean(cycles), statistics.fmean(resid)
    sxx = sum((c - mc) ** 2 for c in cycles)
    slope = sum((c - mc) * (r - mr) for c, r in zip(cycles, resid)) / sxx if sxx else 0.0
    # glitch: the split that best separates residuals into two persistent levels
    glitch = None
    if len(resid) >= 6:
        best = (0.0, None)
        for i in range(3, len(resid) - 2):
            left, right = resid[:i], resid[i:]
            gap = abs(statistics.fmean(right) - statistics.fmean(left))
            spread = (statistics.pstdev(left) + statistics.pstdev(right)) / 2 or 1e-9
            if gap / spread > best[0]:
                best = (gap / spread, i)
        if best[0] > 4 and abs(statistics.fmean(resid[best[1]:]) - statistics.fmean(resid[:best[1]])) > tol * P / 4:
            i = best[1]
            glitch = {"at": ts[i], "shift_s": statistics.fmean(resid[i:]) - statistics.fmean(resid[:i])}
    jitter = statistics.pstdev(resid) if glitch is None else statistics.fmean(
        [statistics.pstdev(resid[:[k for k, t in enumerate(ts) if t == glitch["at"]][0]]),
         statistics.pstdev(resid[[k for k, t in enumerate(ts) if t == glitch["at"]][0]:])])
    now_s = _sec(now) if now is not None else None
    late = (now_s - ts[-1]) if now_s is not None else None
    stopped = late is not None and late > P * (1 + tol)
    return {"period_s": P, "runs": len(ts), "missed": missed, "missed_count": len(missed),
            "drift_s_per_cycle": slope, "glitch": glitch, "jitter_s": jitter,
            "last_run": ts[-1], "since_last_s": late, "stopped": stopped,
            "expected_next": t0 + (cycles[-1] + 1) * P,
            "verdict": "STOPPED" if stopped else ("IRREGULAR" if missed or glitch else "STEADY")}


def _iso(s):
    return datetime.fromtimestamp(s, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def _selftest() -> bool:
    ok = {}
    rng = random.Random("pulsar/selftest")
    day, base = 86400.0, 1_790_000_000.0
    steady = [base + k * day + rng.gauss(0, 60) for k in range(30)]
    r = timing(steady, now=steady[-1] + 3600)
    ok["a steady daily job: period ~ 1 day, STEADY"] = abs(r["period_s"] - day) < 120 and r["verdict"] == "STEADY"
    gap = [t for k, t in enumerate(steady) if k not in (10, 11)]
    rg = timing(gap, now=gap[-1] + 3600)
    ok["planted two missed nights are found with their dates"] = (rg["missed_count"] == 2 and
                                                                abs(rg["missed"][0] - steady[10]) < 600)
    moved = steady[:15] + [t + 3 * 3600 for t in steady[15:]]
    rm = timing(moved, now=moved[-1] + 3600, period=day)
    ok["a job moved 3 hours later and kept there is a glitch"] = (rm["glitch"] is not None and
                                                               abs(rm["glitch"]["shift_s"] - 3 * 3600) < 600)
    creep = [base + k * (day + 120) for k in range(30)]
    rc = timing(creep, now=creep[-1] + 3600, period=day)
    ok["a schedule creeping 2 minutes a night shows drift"] = abs(rc["drift_s_per_cycle"] - 120) < 5
    rs = timing(steady, now=steady[-1] + 5 * day)
    ok["a job silent for 5 days is STOPPED"] = rs["stopped"] and rs["verdict"] == "STOPPED"
    ok["accepts datetimes as well as epoch seconds"] = timing(
        [datetime.fromtimestamp(t, tz=timezone.utc) for t in steady])["runs"] == 30
    try:
        timing([base, base + day])
        ok["planted bad input (2 timestamps) is rejected"] = False
    except ValueError:
        ok["planted bad input (2 timestamps) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    period = float(argv[argv.index("--period") + 1]) if "--period" in argv else None
    ts = []
    for ln in open(argv[0], encoding="utf-8"):
        ln = ln.strip()
        if ln:
            ts.append(float(ln) if ln.replace(".", "", 1).isdigit() else datetime.fromisoformat(ln))
    r = timing(ts, now=datetime.now(timezone.utc), period=period)
    print(f"{r['verdict']}: {r['runs']} runs, period {r['period_s'] / 3600:.2f} h, last {_iso(r['last_run'])}, "
          f"since last {r['since_last_s'] / 3600:.1f} h, missed {r['missed_count']}, "
          f"drift {r['drift_s_per_cycle']:.0f} s/cycle, jitter {r['jitter_s'] / 60:.1f} min")
    for m in r["missed"][:10]:
        print(f"  missed tick ~ {_iso(m)}")
    if r["glitch"]:
        print(f"  glitch at {_iso(r['glitch']['at'])}: shifted {r['glitch']['shift_s'] / 60:.0f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
