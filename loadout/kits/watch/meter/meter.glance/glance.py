"""glance.py: a statusline command that prints "spent N / cap M, rising" from turns.csv.

    statusLine command:  python -S -B .claude/hooks/glance.py        (the statusline JSON on stdin; its cwd is used)
    python glance.py --selftest

Card 134 (meter.glance; bred: budget.meter x budget.tide, crossover; budget.tide does not exist here). Builds the core
only: it reads turns.csv (default <cwd>/.claude/state/turns.csv; rows "turn,tokens[,META]", a header is skipped) and
nothing in this checkout writes that file yet, so a session needs a writer (meter.spark reads the same file). spent =
the sum of tokens; cap = GHM_SPEND_CAP (default 3000000); direction = the last 3 turns' mean against the 3 before
("rising" above 1.1x, "falling" below 0.9x, else "steady"). Prints nothing when there is no file. One short read, no
state. The installer sets statusLine only when none is set. Cost every session: 0 at start; one run a redraw.
Measured: not measured.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

TURNS = Path(".claude") / "state" / "turns.csv"


def tokens(path: Path) -> list[int]:
    try:
        cells = [line.split(",") for line in path.read_text(encoding="utf-8").splitlines()]
    except OSError:
        return []
    return [int(c[1]) for c in cells if len(c) > 1 and c[1].strip().isdigit()]


def direction(rows: list[int]) -> str:
    now, before = rows[-3:], rows[-6:-3]
    if not before:
        return "steady"
    ratio = (sum(now) / len(now)) / max(sum(before) / len(before), 1)
    return "rising" if ratio > 1.1 else "falling" if ratio < 0.9 else "steady"


def line(rows: list[int]) -> str:
    text = os.environ.get("GHM_SPEND_CAP", "")
    cap = int(float(text)) if text.replace(".", "", 1).isdigit() and float(text) > 0 else 3_000_000
    return f"spent {sum(rows)} / cap {cap}, {direction(rows)}"


def main() -> int:
    try:
        cwd = json.loads(sys.stdin.read() or "{}").get("cwd") or "."
    except (ValueError, AttributeError):
        cwd = "."
    rows = tokens(Path(cwd) / TURNS)
    print(line(rows) if rows else "", end="")
    return 0


def selftest() -> int:
    import tempfile
    here = Path(tempfile.mkdtemp()) / "turns.csv"
    here.write_text("turn,tokens,meta\n" + "\n".join(f"{n},{t}," for n, t in enumerate([10, 10, 10, 30, 30, 30], 1)) + "\n", encoding="utf-8")
    bad = []
    got = line(tokens(here))
    bad += [f"wanted 'spent 120 / cap 3000000, rising': {got}"] * (got != "spent 120 / cap 3000000, rising")
    bad += ["falling not seen"] * (direction([30, 30, 30, 10, 10, 10]) != "falling")
    bad += ["steady not seen"] * (direction([10, 10, 10, 10, 10, 10]) != "steady")
    bad += ["rows from a missing file"] * (tokens(here.with_name("none.csv")) != [])
    for item in bad:
        print("  " + item)
    print("meter.glance FAILED" if bad else "meter.glance OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
