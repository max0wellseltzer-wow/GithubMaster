"""superposition.py - the geologist's law of superposition, read on an append-only log.

In undisturbed strata the lower layer is older. In an append-only log the later line is younger. A line whose
timestamp is older than lines above it is an INTRUSION (backfilled, re-ordered, merged in out of order); a run of
three or more lines whose timestamps fall line after line is an OVERTURNED FOLD (a block pasted in reverse).
The minimal set of intrusions is the complement of the longest non-decreasing subsequence of timestamps (patience
sort, O(n log n)) - removing exactly those lines restores order, and no smaller set does.

    python superposition.py LOG [--field time_utc] [--slack 2s] [--json]
    python superposition.py --selftest

Time per line: JSON lines use --field (default: the first of time_utc, ts, time, at, timestamp, created); other
lines use the first ISO-8601 timestamp found in the text. Lines with no time are counted and skipped.
--slack ignores intrusions displaced by no more than that (clock jitter between writers).
Exit 0 CONFORMABLE, 1 INTRUDED or OVERTURNED, 2 bad input. Read-only.
"""
from __future__ import annotations

import argparse
import bisect
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ISO = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:?\d\d)?")
FIELDS = ("time_utc", "ts", "time", "at", "timestamp", "created")
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def parse_time(v) -> float:
    if isinstance(v, (int, float)):
        return v / 1000.0 if v > 1e11 else float(v)
    s = str(v).strip().replace(" ", "T", 1)
    try:
        f = float(s)
        return f / 1000.0 if f > 1e11 else f
    except ValueError:
        pass
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def line_time(line: str, field=None):
    s = line.strip()
    if s.startswith("{"):
        try:
            obj = json.loads(s)
        except ValueError:
            obj = None
        if isinstance(obj, dict):
            for f in ([field] if field else FIELDS):
                if f in obj and obj[f] not in (None, ""):
                    return parse_time(obj[f])
            return None
    m = ISO.search(s)
    return parse_time(m.group(0)) if m else None


def lnds(xs):
    """Indices of one longest non-decreasing subsequence of xs."""
    tails, tails_idx, prev = [], [], [-1] * len(xs)
    for i, x in enumerate(xs):
        k = bisect.bisect_right(tails, x)
        if k == len(tails):
            tails.append(x)
            tails_idx.append(i)
        else:
            tails[k] = x
            tails_idx[k] = i
        prev[i] = tails_idx[k - 1] if k else -1
    out, i = [], tails_idx[-1] if tails_idx else -1
    while i != -1:
        out.append(i)
        i = prev[i]
    return out[::-1]


def strata(times, slack=0.0):
    """times: list of (line_no, t). Pure core."""
    ts = [t for _, t in times]
    keep = set(lnds(ts))
    n = len(ts)
    after_min, m = [0.0] * n, float("inf")             # min kept time strictly after j
    for j in range(n - 1, -1, -1):
        after_min[j] = m
        if j in keep:
            m = min(m, ts[j])
    intrusions, run_max = [], float("-inf")             # max kept time before j
    for j, (ln, t) in enumerate(times):
        if j in keep:
            run_max = max(run_max, t)
            continue
        # how far the line sits outside the band its neighbours in the ordered sequence allow
        disp = run_max - t if t < run_max else t - after_min[j]
        if disp > slack:
            intrusions.append({"line": ln, "displacement_s": disp,
                               "kind": "older than a line above" if t < run_max else "newer than a line below"})
    folds, start = [], 0
    for j in range(1, len(ts) + 1):
        if j == len(ts) or not ts[j] < ts[j - 1]:
            if j - start >= 3:
                folds.append({"from_line": times[start][0], "to_line": times[j - 1][0], "length": j - start})
            start = j
    verdict = "OVERTURNED" if folds else "INTRUDED" if intrusions else "CONFORMABLE"
    return {"records": len(ts), "intrusions": intrusions, "folds": folds, "verdict": verdict}


def read(path, field=None):
    times, untimed = [], 0
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                t = line_time(line, field)
            except ValueError:
                t = None
            if t is None:
                untimed += 1
            else:
                times.append((n, t))
    return times, untimed


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    check("lnds keeps ties (non-decreasing)", [ [1, 2, 2, 3][i] for i in lnds([1, 2, 2, 3])] == [1, 2, 2, 3])
    check("lnds length on a scramble", len(lnds([3, 1, 2, 5, 4, 6])) == 4)
    r = strata(list(enumerate([10, 20, 30, 15, 40, 50], 1)))
    check("one backfilled line is the only intrusion", [i["line"] for i in r["intrusions"]] == [4]
          and r["intrusions"][0]["displacement_s"] == 15 and r["verdict"] == "INTRUDED")
    r = strata(list(enumerate([10, 20, 100, 30, 40, 50], 1)))
    check("a future-stamped line is the intrusion, not the five after it", [i["line"] for i in r["intrusions"]] == [3])
    r = strata(list(enumerate([10, 20, 60, 50, 40, 70], 1)))
    check("reversed block of 3 is an overturned fold", r["verdict"] == "OVERTURNED"
          and r["folds"] == [{"from_line": 3, "to_line": 5, "length": 3}])
    r = strata(list(enumerate([10, 20, 19, 30], 1)), slack=2)
    check("slack forgives jitter", r["verdict"] == "CONFORMABLE")
    check("slack does not forgive more than slack", strata(list(enumerate([10, 20, 17, 30], 1)), slack=2)["verdict"]
          == "INTRUDED")
    check("displacement exactly at slack is forgiven", strata(list(enumerate([10, 20, 18, 30], 1)), slack=2)["verdict"]
          == "CONFORMABLE")
    r = strata(list(enumerate([10, 12, 100, 1, 20, 30], 1)))
    check("displacement measured against ordered lines only", [(i["line"], i["displacement_s"])
                                                               for i in r["intrusions"]] == [(3, 80), (4, 11)])
    check("integer epoch milliseconds in JSON", parse_time(1791263000000) == 1791263000.0)
    check("two-line dip is not a fold", strata(list(enumerate([10, 30, 20, 40], 1)))["folds"] == [])
    check("equal timestamps are conformable", strata(list(enumerate([5, 5, 5], 1)))["verdict"] == "CONFORMABLE")
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "c.jsonl"
        p.write_bytes(b'{"seq":0,"time_utc":"2026-10-06T04:13:04+00:00"}\r\n'
                      b'{"seq":1,"time_utc":"2026-10-06T04:40:00+00:00"}\r\n'
                      b'{"seq":2,"time_utc":"2026-10-06T04:55:07+00:00"}\r\n'
                      b'not json, at 2026-10-06 04:20:00Z by hand\r\n'
                      b'{"seq":3}\r\n'
                      b'{"seq":4,"ts":1791263000}\r\n')
        times, untimed = read(p)
        check("reads JSON field, ISO in text, epoch; counts untimed", len(times) == 5 and untimed == 1)
        r = strata(times)
        check("hand line dated before the lines above is the intrusion", [i["line"] for i in r["intrusions"]] == [4]
              and r["intrusions"][0]["displacement_s"] == 35 * 60 + 7)
        check("cli exit 1 on intrusion", main([str(p)]) == 1)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", nargs="?")
    ap.add_argument("--field")
    ap.add_argument("--slack", default="0")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.log:
        ap.error("LOG required")
    try:
        m = re.fullmatch(r"(\d+(?:\.\d+)?)([smhd]?)", a.slack.strip())
        if not m:
            raise ValueError(f"bad --slack {a.slack!r}")
        slack = float(m.group(1)) * _UNITS[m.group(2) or "s"]
        times, untimed = read(a.log, a.field)
        if not times:
            raise ValueError("no timestamped lines")
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    r = strata(times, slack)
    r["untimed_lines"] = untimed
    if a.json:
        print(json.dumps(r, indent=1))
    else:
        print(f"{r['verdict']}: {r['records']} timed lines ({untimed} untimed), {len(r['intrusions'])} intrusion(s), "
              f"{len(r['folds'])} overturned fold(s)")
        for i in r["intrusions"][:50]:
            print(f"  INTRUSION line {i['line']}: {i['displacement_s']:g}s {i['kind']}")
        for f in r["folds"]:
            print(f"  FOLD lines {f['from_line']}-{f['to_line']} ({f['length']} lines, time runs backwards)")
    return 0 if r["verdict"] == "CONFORMABLE" else 1


if __name__ == "__main__":
    sys.exit(main())
