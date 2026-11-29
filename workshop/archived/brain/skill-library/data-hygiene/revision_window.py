"""revision_window.py - how far back does a feed revise its bars? Compare two snapshots of the same feed taken some
hours apart and report, per feed, which overlapping bars changed and how deep the deepest change reaches.

    python revision_window.py --pair tradingview snapA.csv snapB.csv [--pair binance a.csv b.csv ...] [--rel-tol 1e-9]
    python revision_window.py --selftest

A snapshot is a CSV with a header: one time column (time / date / datetime / timestamp; ISO text or epoch seconds or
milliseconds) and numeric columns (open, high, low, close, volume, ...). snapA is the EARLIER fetch. For each pair:
  overlap N bars, changed K (columns), removed (in A, not in B), deepest change at bar T = H hours before A's last bar.
Bars older than H (plus a margin you choose) are the ones safe to compare against or score on. Read-only; no network:
you take the two snapshots (or a stored one and a fresh one) yourself. Exit 0 no revisions, 1 some revised, 2 bad input.
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

TIME_COLS = ("time", "date", "datetime", "timestamp", "ts", "open_time")


def parse_time(s: str) -> datetime | None:
    s = s.strip()
    if not s:
        return None
    try:
        v = float(s)
        if v > 1e11:                      # milliseconds
            v /= 1000.0
        return datetime.fromtimestamp(v, tz=timezone.utc)
    except ValueError:
        pass
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def read_snapshot(path: Path) -> tuple[dict, list[str]]:
    """-> ({time: {col: float}}, numeric column names). CRLF-safe (newline='')."""
    text = path.read_text(encoding="utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    if not rows:
        raise ValueError(f"{path}: no rows")
    cols = list(rows[0].keys())
    tcol = next((c for c in cols if c.strip().lower() in TIME_COLS), None)
    if tcol is None:
        raise ValueError(f"{path}: no time column (one of {', '.join(TIME_COLS)})")
    bars: dict = {}
    num_cols = [c for c in cols if c != tcol]
    for r in rows:
        t = parse_time(r[tcol])
        if t is None:
            raise ValueError(f"{path}: unreadable time {r[tcol]!r}")
        vals = {}
        for c in num_cols:
            try:
                vals[c.strip().lower()] = float(r[c])
            except (TypeError, ValueError):
                vals[c.strip().lower()] = None
        bars[t] = vals
    return bars, [c.strip().lower() for c in num_cols]


def differs(a, b, rel_tol: float) -> bool:
    if a is None or b is None:
        return a is not b
    return abs(a - b) > rel_tol * max(1.0, abs(a), abs(b))


def compare(a: dict, b: dict, rel_tol: float = 1e-9) -> dict:
    overlap = sorted(set(a) & set(b))
    changed = []
    for t in overlap:
        cols = sorted(c for c in set(a[t]) | set(b[t]) if differs(a[t].get(c), b[t].get(c), rel_tol))
        if cols:
            changed.append((t, cols))
    last_a = max(a)
    removed = sorted(t for t in a if t not in b and t >= min(b)) if b else sorted(a)
    deepest = min((t for t, _ in changed), default=None)
    depth = (last_a - deepest) if deepest is not None else timedelta(0)
    return {"overlap": len(overlap), "changed": changed, "removed": removed, "deepest": deepest,
            "depth": depth, "last_a": last_a, "new_in_b": sum(1 for t in b if t > last_a)}


def hours(td: timedelta) -> float:
    return td.total_seconds() / 3600.0


def report(name: str, r: dict) -> list[str]:
    head = (f"{name}: overlap {r['overlap']} bars, changed {len(r['changed'])}, removed {len(r['removed'])}, "
            f"new in B {r['new_in_b']}")
    if not r["changed"] and not r["removed"]:
        return [head, f"  no revisions: every overlapping bar identical (A's last bar {r['last_a']:%Y-%m-%d %H:%M}Z)"]
    out = [head]
    if r["deepest"] is not None:
        out.append(f"  deepest change at {r['deepest']:%Y-%m-%d %H:%M}Z = {hours(r['depth']):.1f} h before A's last bar"
                   f" -> trust only bars older than {hours(r['depth']):.0f} h (+ a margin) for comparisons/scoring")
    for t, cols in r["changed"][:5]:
        out.append(f"  changed {t:%Y-%m-%d %H:%M}Z: {', '.join(cols)}")
    if len(r["changed"]) > 5:
        out.append(f"  ... {len(r['changed']) - 5} more changed bars")
    for t in r["removed"][:3]:
        out.append(f"  removed {t:%Y-%m-%d %H:%M}Z (in A, gone from B)")
    return out


def _snap(path: Path, start: datetime, n: int, revise_last: int = 0, drop: tuple = (), crlf: bool = False,
          shift: int = 0) -> None:
    nl = "\r\n" if crlf else "\n"
    lines = ["time,open,high,low,close,volume"]
    for i in range(shift, n + shift):
        t = start + timedelta(hours=i)
        if i in drop:
            continue
        c = 100.0 + i + (0.5 if i >= n + shift - revise_last and revise_last else 0.0)
        lines.append(f"{t.isoformat().replace('+00:00', 'Z')},{100 + i},{c + 1},{99 + i},{c},{1000 + i}")
    path.write_bytes((nl.join(lines) + nl).encode("utf-8"))


def _selftest() -> bool:
    d = Path(tempfile.mkdtemp(prefix="revwin_"))
    t0 = datetime(2026, 10, 1, tzinfo=timezone.utc)
    ok = {}
    _snap(d / "a.csv", t0, 200)
    _snap(d / "same.csv", t0, 200, crlf=True)
    a, cols = read_snapshot(d / "a.csv")
    b, _ = read_snapshot(d / "same.csv")
    r = compare(a, b)
    ok["identical snapshots (CRLF vs LF): no revisions"] = not r["changed"] and not r["removed"] and r["overlap"] == 200
    ok["columns read"] = cols == ["open", "high", "low", "close", "volume"]
    # B fetched 10 h later: 10 new bars, and the feed revised the last 52 bars A knew (B's last 62)
    lines = ["time,open,high,low,close,volume"]
    for i in range(10, 210):
        t = t0 + timedelta(hours=i)
        c = 100.0 + i + (0.5 if 148 <= i < 200 else 0.0)
        lines.append(f"{int(t.timestamp() * 1000)},{100 + i},{c + 1},{99 + i},{c},{1000 + i}")
    (d / "b.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    b2, _ = read_snapshot(d / "b.csv")
    r = compare(a, b2)
    ok["epoch-ms times parsed and aligned (overlap 190)"] = r["overlap"] == 190
    ok["52 revised bars found"] = len(r["changed"]) == 52
    ok["depth = 51 h before A's last bar"] = abs(hours(r["depth"]) - 51.0) < 1e-9
    ok["changed columns are high and close only"] = r["changed"][0][1] == ["close", "high"]
    ok["10 new bars in B"] = r["new_in_b"] == 10
    _snap(d / "drop.csv", t0, 200, drop=(150,))
    r = compare(a, read_snapshot(d / "drop.csv")[0])
    ok["a bar deleted by the feed is reported"] = len(r["removed"]) == 1 and r["removed"][0] == t0 + timedelta(hours=150)
    ok["tiny float noise is not a revision"] = not differs(100.0, 100.0 + 1e-12, 1e-9) and differs(100.0, 100.5, 1e-9)
    rep = report("tv", compare(a, b2))
    ok["report names the trust cutoff"] = "51.0 h before" in rep[1] and "older than 51 h" in rep[1]
    (d / "bad.csv").write_text("x,y\n1,2\n", encoding="utf-8")
    try:
        read_snapshot(d / "bad.csv")
        ok["no time column refused"] = False
    except ValueError:
        ok["no time column refused"] = True
    for k, good in ok.items():
        print(("PASS " if good else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pair", nargs=3, action="append", metavar=("NAME", "EARLIER", "LATER"))
    ap.add_argument("--rel-tol", type=float, default=1e-9)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.pair:
        ap.print_usage()
        return 2
    revised = False
    for name, pa, pb in a.pair:
        try:
            r = compare(read_snapshot(Path(pa))[0], read_snapshot(Path(pb))[0], a.rel_tol)
        except (OSError, ValueError) as exc:
            print(f"{name}: BAD INPUT {exc}")
            return 2
        revised |= bool(r["changed"] or r["removed"])
        print("\n".join(report(name, r)))
    return 1 if revised else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
