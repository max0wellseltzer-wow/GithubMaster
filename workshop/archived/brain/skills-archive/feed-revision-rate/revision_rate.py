"""revision_rate.py - how often, how far and until what age does a feed revise its bars?

Give 2+ snapshots of the newest bars of ONE feed, each with the time it was fetched (PATH@FETCH_UTC). For every pair
of consecutive snapshots (A earlier, B later) and every bar in both, the bar's AGE at A's fetch is counted in whole
bars since it closed (OPEN = it had not closed yet when A was fetched). Per age bucket the tool reports
observations, how many changed by B (any numeric column beyond --rel-tol), the change rate, the largest relative
change and in which column. SETTLE AGE = the youngest age from which no older bucket ever changed (needs at least
--min-obs observations at or beyond it, else UNKNOWN). A snapshot CSV has a header with one time column (time /
date / datetime / timestamp / ts / open_time; ISO or epoch s/ms = the bar's OPEN time) and numeric columns.

    python revision_rate.py --bar 1h snapA.csv@2026-10-09T04:29Z snapB.csv@2026-10-09T05:41Z snapC.csv@... [--json]
    python revision_rate.py --selftest

No network: you take the snapshots (e.g. keep the newest K bars of every fetch the screener already makes).
Exit 0 settled (closed bars never changed after the settle age), 1 not settled / unknown, 2 bad input.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

TIME_COLS = ("time", "date", "datetime", "timestamp", "ts", "open_time")
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


def dur(s) -> float:
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smhdw]?)\s*", str(s).lower())
    if not m:
        raise ValueError(f"bad duration {s!r}")
    return float(m.group(1)) * _UNITS[m.group(2) or "s"]


def ts(s) -> float:
    s = str(s).strip()
    try:
        v = float(s)
        return v / 1000.0 if v > 1e11 else v
    except ValueError:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def load(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        cols = {c.lower().strip(): c for c in (rd.fieldnames or [])}
        tcol = next((cols[c] for c in TIME_COLS if c in cols), None)
        if tcol is None:
            raise ValueError(f"{path}: no time column (one of {TIME_COLS})")
        out = {}
        for r in rd:
            vals = {}
            for k, v in r.items():
                if k == tcol or v is None:
                    continue
                try:
                    vals[k.lower().strip()] = float(v)
                except ValueError:
                    pass
            out[ts(r[tcol])] = vals
    return out


def rel(a, b) -> float:
    return abs(a - b) / max(abs(a), abs(b), 1e-12)


def revision_table(snaps, bar_s, rel_tol=1e-9):
    """snaps: list of (fetch_epoch, {bar_open: {col: value}}) - pure core."""
    snaps = sorted(snaps, key=lambda s: s[0])
    buckets, removed = {}, 0
    for (fa, a), (fb, b) in zip(snaps, snaps[1:]):
        for t, va in a.items():
            if t not in b:
                if t >= min(b, default=math.inf):      # inside B's range but gone: a removed bar
                    removed += 1
                continue
            close = t + bar_s
            age = -1 if close > fa else int((fa - close) // bar_s)
            bk = buckets.setdefault(age, {"n": 0, "changed": 0, "max_rel": 0.0, "col": None})
            bk["n"] += 1
            worst, wcol = 0.0, None
            for c, x in va.items():
                if c in b[t]:
                    r = rel(x, b[t][c])
                    if r > worst:
                        worst, wcol = r, c
            if worst > rel_tol:
                bk["changed"] += 1
                if worst > bk["max_rel"]:
                    bk["max_rel"], bk["col"] = worst, wcol
    return buckets, removed


def settle_age(buckets, min_obs=10):
    """Youngest closed age a such that no bucket >= a changed; None if the oldest changed bucket is the oldest seen;
    'UNKNOWN' if fewer than min_obs observations back it."""
    closed = sorted(a for a in buckets if a >= 0)
    if not closed:
        return "UNKNOWN"
    changed = [a for a in buckets if buckets[a]["changed"]]
    a0 = max(changed) + 1 if changed else 0
    a0 = max(a0, 0)
    if a0 > closed[-1]:
        return None
    if sum(buckets[a]["n"] for a in closed if a >= a0) < min_obs:
        return "UNKNOWN"
    return a0


def render(buckets, removed, settle, bar_s):
    out = [f"{'age':>6} {'obs':>6} {'changed':>8} {'rate':>7}  max change"]
    for a in sorted(buckets):
        b = buckets[a]
        lab = "OPEN" if a < 0 else f"{a}"
        mx = f"{b['max_rel'] * 100:.3g}% ({b['col']})" if b["changed"] else "-"
        out.append(f"{lab:>6} {b['n']:>6} {b['changed']:>8} {b['changed'] / b['n']:>7.1%}  {mx}")
    out.append(f"removed bars: {removed}")
    if settle is None:
        out.append("SETTLE AGE: NOT SETTLED within the observed ages (the oldest bucket still changed)")
    elif settle == "UNKNOWN":
        out.append("SETTLE AGE: UNKNOWN (too few closed-bar observations)")
    else:
        out.append(f"SETTLE AGE: {settle} bar(s) after close = {settle * bar_s / 3600:g} h "
                   "(no bar this old or older changed)")
    return "\n".join(out)


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    H = 3600.0
    t0 = ts("2026-10-09T00:00:00Z")

    def snap(fetch, n, revise_age=None, open_bump=0.0):
        bars = {}
        for k in range(n):
            t = t0 + k * H
            if t + H > fetch + H:          # bars that do not exist yet
                continue
            v = {"close": 100.0 + k, "volume": 10.0}
            age = -1 if t + H > fetch else int((fetch - t - H) // H)
            if age == -1:
                v["volume"] += open_bump
            if revise_age is not None and age == revise_age:
                v["close"] += 1.0
            bars[t] = v
        return fetch, bars

    # feed where only the open bar changes (exchange-like)
    s = [snap(t0 + 20 * H + 1800, 24, open_bump=5.0 * i) for i in range(3)]
    s = [(t0 + 20 * H + 1800 + i * 600, b) for i, (_, b) in enumerate(s)]
    bk, rm = revision_table(s, H)
    check("open bar changes are bucketed OPEN", bk[-1]["changed"] == 2 and bk[-1]["col"] == "volume")
    check("max change is the largest, not the last", abs(bk[-1]["max_rel"] - 5 / 15) < 1e-12)
    check("closed bars never changed", all(bk[a]["changed"] == 0 for a in bk if a >= 0))
    check("settle age 0 when only open bars change", settle_age(bk) == 0)
    # feed that revises bars aged 2 (TradingView-like): A revises nothing, B shows age-2 bars changed
    a = snap(t0 + 20 * H + 60, 24)
    b = snap(t0 + 20 * H + 120, 24, revise_age=2)
    bk, _ = revision_table([a, b], H)
    check("age-2 revision detected", bk[2]["changed"] == 1 and abs(bk[2]["max_rel"] - 1 / 118) < 1e-9)
    check("settle age 3 after an age-2 revision", settle_age(bk) == 3)
    bk2, _ = revision_table([a, snap(t0 + 20 * H + 120, 24, revise_age=19)], H)
    check("NOT SETTLED when the oldest bucket changed", settle_age(bk2) is None)
    check("UNKNOWN on too few observations", settle_age(bk, min_obs=1000) == "UNKNOWN")
    check("tolerance hides float noise", revision_table([(t0 + 9 * H, {t0: {"close": 1.0}}),
                                                         (t0 + 10 * H, {t0: {"close": 1.0 + 1e-12}})], H)[0][8]["changed"] == 0)
    bk3, rm3 = revision_table([(t0 + 5 * H, {t0: {"c": 1.0}, t0 + H: {"c": 1.0}, t0 + 2 * H: {"c": 1.0}}),
                               (t0 + 6 * H, {t0: {"c": 1.0}, t0 + 2 * H: {"c": 1.0}})], H)
    check("bar gone inside the later range counts as removed", rm3 == 1)
    check("age boundary: bar closed exactly at fetch is age 0", 0 in revision_table(
        [(t0 + H, {t0: {"c": 1.0}}), (t0 + 2 * H, {t0: {"c": 1.0}})], H)[0])
    with tempfile.TemporaryDirectory() as td:
        p1, p2 = Path(td) / "a.csv", Path(td) / "b.csv"
        p1.write_text("timestamp,open,close,volume\r\n1791504000000,1,2,3\r\n1791507600000,1,2,3\r\n", encoding="utf-8")
        p2.write_text("Time,open,close,volume\n2026-10-09T00:00:00Z,1,2.5,3\n2026-10-09T01:00:00Z,1,2,3\n",
                      encoding="utf-8")
        check("csv loader reads ms epoch and ISO, CRLF", sorted(load(p1)) == sorted(load(p2)))
        rc = main(["--bar", "1h", f"{p1}@2026-10-09T03:00:00Z", f"{p2}@2026-10-09T04:00:00Z", "--min-obs", "1"])
        check("cli exit 1 when the oldest bucket changed", rc == 1)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("snaps", nargs="*", help="PATH@FETCH_UTC")
    ap.add_argument("--bar", default="1h")
    ap.add_argument("--rel-tol", type=float, default=1e-9)
    ap.add_argument("--min-obs", type=int, default=10)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    try:
        if len(a.snaps) < 2:
            raise ValueError("need at least 2 snapshots as PATH@FETCH_UTC")
        snaps = []
        for s in a.snaps:
            path, at, fetch = s.rpartition("@")
            if not at:
                raise ValueError(f"{s!r}: missing @FETCH_UTC")
            snaps.append((ts(fetch), load(path)))
        bar_s = dur(a.bar)
        bk, rm = revision_table(snaps, bar_s, a.rel_tol)
        st = settle_age(bk, a.min_obs)
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"buckets": {str(k): v for k, v in sorted(bk.items())}, "removed": rm, "settle_age": st}))
    else:
        print(render(bk, rm, st, bar_s))
    return 0 if isinstance(st, int) else 1


if __name__ == "__main__":
    sys.exit(main())
