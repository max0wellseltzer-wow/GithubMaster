"""rhythmGHM - when in the day the work is cheap: commits (git) against session tokens (transcripts), by hour.

    ghm rhythm [<ws>] [--days 30] [--json]
    python loadout/rhythmGHM.py --selftest

The almanac knows when commits land; usage knows what sessions spent; neither knows what a commit costs at
9 in the morning against 1 at night. This joins them over the last --days days, in 3-hour bands of local time:
commits that landed in the band, sessions that began in it, the fresh tokens those sessions spent (input, cache
writes and output: cache reads are left out, as in usage's own weights) and the tokens per commit. Then the
cheapest and the dearest band, so a long task or a `ghm away` run can be put where work has been cheap.
A band with no commit has no price. Read-only; transcripts are read where `ghm usage` reads them.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
BAND = 3


def bands(commits: list[dict], sessions: list[dict], since: datetime) -> list[dict]:
    """commits: {date 'YYYY-MM-DD', hour}; sessions: {began aware datetime, in, write, out}."""
    rows = [{"band": f"{h:02d}-{h + BAND:02d}", "commits": 0, "sessions": 0, "tokens": 0} for h in range(0, 24, BAND)]
    day = since.astimezone().date().isoformat()
    for c in commits:
        if c["date"] >= day:
            rows[c["hour"] // BAND]["commits"] += 1
    for s in sessions:
        at = s.get("began")
        if at and at >= since:
            row = rows[at.astimezone().hour // BAND]
            row["sessions"] += 1
            row["tokens"] += s.get("in", 0) + s.get("write", 0) + s.get("out", 0)
    for row in rows:
        row["per_commit"] = row["tokens"] // row["commits"] if row["commits"] else None
    return rows


def k(n: int | None) -> str:
    return "-" if n is None else f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(n)


def render(name: str, days: int, rows: list[dict]) -> str:
    out = [f"rhythm  {name}, last {days} days, local time", f"  {'hours':<7}{'commits':>8}{'sessions':>10}{'tokens':>9}{'a commit':>10}"]
    top = max((r["tokens"] for r in rows), default=0) or 1
    for r in rows:
        out.append(f"  {r['band']:<7}{r['commits']:>8}{r['sessions']:>10}{k(r['tokens']):>9}{k(r['per_commit']):>10}  "
                   + "#" * round(12 * r["tokens"] / top))
    priced = [r for r in rows if r["per_commit"] is not None and r["sessions"]]
    if len(priced) >= 2:
        cheap, dear = min(priced, key=lambda r: r["per_commit"]), max(priced, key=lambda r: r["per_commit"])
        out.append(f"CHEAPEST {cheap['band']}: {k(cheap['per_commit'])} tokens a commit; DEAREST {dear['band']}: "
                   f"{k(dear['per_commit'])} ({dear['per_commit'] / max(cheap['per_commit'], 1):.1f}x)")
    else:
        out.append("NOT ENOUGH: fewer than two bands have both sessions and commits")
    return "\n".join(out)


def selftest() -> int:
    now = datetime(2026, 12, 19, 12, tzinfo=timezone.utc)
    local = lambda h: datetime(2026, 12, 18, h).astimezone()          # noqa: E731
    commits = [{"date": "2026-12-18", "hour": 9}] * 4 + [{"date": "2026-12-18", "hour": 23}] + [{"date": "2020-01-01", "hour": 9}]
    sessions = [{"began": local(10), "in": 1000, "write": 1000, "out": 2000},
                {"began": local(22), "in": 10000, "write": 0, "out": 10000},
                {"began": local(22) - timedelta(days=400), "in": 99, "write": 0, "out": 0}]
    rows = {r["band"]: r for r in bands(commits, sessions, now - timedelta(days=30))}
    assert rows["09-12"] == {"band": "09-12", "commits": 4, "sessions": 1, "tokens": 4000, "per_commit": 1000}, rows["09-12"]
    assert rows["21-24"]["per_commit"] == 20000 and rows["00-03"]["per_commit"] is None
    text = render("x", 30, list(rows.values()))
    assert "CHEAPEST 09-12: 1k" in text and "DEAREST 21-24: 20k (20.0x)" in text, text
    print("rhythmGHM selftest OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ghm rhythm", description="commits against session tokens, by hour of day")
    ap.add_argument("ws", nargs="?", default=".")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    o = ap.parse_args(argv)
    if o.selftest:
        return selftest()
    import almanacGHM
    import usageGHM
    ws = Path(o.ws).resolve()
    if not ws.is_dir():
        print(f"REFUSED: {ws.as_posix()} is not a folder")
        return 2
    commits, _ = almanacGHM.parse(ws)
    rows = bands(commits, usageGHM.rows_for(ws), datetime.now(timezone.utc) - timedelta(days=o.days))
    print(json.dumps(rows) if o.json else render(ws.name, o.days, rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
