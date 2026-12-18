"""packet.expiry: state-packet lines older than N days move under `expired:`, so a session does not load them.

    python -S -B .claude/hooks/expiry.py PACKET --days N [--today YYYY-MM-DD]   rewrites PACKET
    python expiry.py --selftest

A line carrying @YYYY-MM-DD is dated. When it is more than N days before today it moves below the line `expired:` at
the end of the file. Everything above `expired:` is what a session loads. Lines with no date never move, and a second
run moves nothing twice. Card 250. Bred from packet.state x logrotate (conjugation; far: a log tool ages lines out by
date). Why: a packet fact that is weeks old is trusted when it should not be. Cost every session: 0 at start; the
packet shrinks by what expired. Floor: no live line moves (0 in 100). Dies if: packets are rewritten each session,
so nothing ever ages. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

DATED = re.compile(r"@(\d{4})-(\d{2})-(\d{2})")
MARK = "expired:"


def age_in_days(line: str, today: date) -> int | None:
    found = DATED.search(line)
    if not found:
        return None
    try:
        return (today - date(*map(int, found.groups()))).days
    except ValueError:
        return None


def expire(text: str, days: int, today: date) -> str:
    rows = text.splitlines()
    cut = rows.index(MARK) if MARK in rows else len(rows)
    live, old = rows[:cut], rows[cut + 1:]
    moved = [x for x in live if (age_in_days(x, today) or -1) > days]
    keep = [x for x in live if x not in moved]
    tail = old + moved
    return "\n".join(keep + ([MARK] + tail if tail else [])) + "\n"


def selftest() -> int:
    import subprocess
    import tempfile
    today, bad = date(2026, 12, 4), []
    packet = "- keep @2026-12-03 decision a\n- old @2026-10-01 decision b\n- undated line\n"
    once = expire(packet, 10, today)
    live = once.split(MARK)[0]
    bad += ["a live line moved"] * ("keep @2026-12-03" not in live or "undated line" not in live)
    bad += ["an old line stayed live"] * ("old @2026-10-01" in live)
    bad += ["an old line was not under expired:"] * (not once.endswith(MARK + "\n- old @2026-10-01 decision b\n"))
    bad += ["a second run moved a line again"] * (expire(once, 10, today) != once)
    fresh = "- a @2026-12-01\n- b\n"
    bad += ["a packet with nothing old was changed"] * (expire(fresh, 10, today) != fresh)
    path = Path(tempfile.mkdtemp()) / "packet.md"
    path.write_text(packet, encoding="utf-8")
    ran = subprocess.run([sys.executable, "-S", "-B", __file__, str(path), "--days", "10", "--today", "2026-12-04"])
    bad += ["the command did not rewrite the file"] * (path.read_text(encoding="utf-8") != once or ran.returncode != 0)
    for item in bad:
        print("  " + item)
    print("packet.expiry FAILED" if bad else "packet.expiry OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 4 or sys.argv[2] != "--days":
        sys.exit("usage: expiry.py PACKET --days N [--today YYYY-MM-DD] | --selftest")
    stamp = date.fromisoformat(sys.argv[sys.argv.index("--today") + 1]) if "--today" in sys.argv else date.today()
    target = Path(sys.argv[1])
    target.write_text(expire(target.read_text(encoding="utf-8"), int(sys.argv[3]), stamp), encoding="utf-8")
