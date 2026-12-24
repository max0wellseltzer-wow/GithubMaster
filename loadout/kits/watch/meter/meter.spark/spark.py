"""spark.py [turns.csv]: the last 20 turns' cost as 20 block characters, an M under each META turn.

    python -S -B .claude/hooks/spark.py [path]      default path: scratch/spend/turns.csv
    python spark.py --selftest

Card 135 (meter.spark; bred: budget.plot x turn-cost-by-tag, crossover; budget.plot does not exist here). Reads
the newest session's rows of spend.perturn's file, "turn,tokens,tag,session" (a header is skipped; meter.glance reads
it too; until 2026-12-24 both looked for .claude/state/turns.csv, which nothing ever wrote). Two lines, both 20 characters wide (shorter histories pad on the left): blocks scaled
to the largest of the 20, and "M" where the third column says META (any case), else a space. Prints nothing and
exits 1 with no rows. Cost every session: 0 at start. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

BLOCKS, WIDTH = "▁▂▃▄▅▆▇█", 20


def rows(path: Path) -> list[tuple[int, bool]]:
    try:
        cells = [line.split(",") for line in path.read_text(encoding="utf-8").splitlines()]
    except OSError:
        return []
    return [(int(c[1]), len(c) > 2 and c[2].strip().upper() == "META")
            for c in cells if len(c) > 1 and c[1].strip().isdigit() and c[3:] == cells[-1][3:]]


def spark(found: list[tuple[int, bool]]) -> tuple[str, str]:
    last = found[-WIDTH:]
    big = max((t for t, _ in last), default=0) or 1
    bars = "".join(BLOCKS[min(7, t * 8 // (big + 1))] for t, _ in last)
    return bars.rjust(WIDTH), "".join("M" if m else " " for _, m in last).rjust(WIDTH)


def main(argv: list[str]) -> int:
    found = rows(Path(argv[0]) if argv else Path("scratch") / "spend" / "turns.csv")
    if not found:
        return 1
    print("\n".join(spark(found)))
    return 0


def selftest() -> int:
    import tempfile
    here = Path(tempfile.mkdtemp()) / "turns.csv"
    here.write_text("turn,tokens,meta\n" + "\n".join(f"{n},{n * 10},{'META' if n % 5 == 0 else ''}" for n in range(1, 31)) + "\n", encoding="utf-8")
    bars, marks = spark(rows(here))
    bad = [f"width {len(bars)}/{len(marks)}, wanted 20"] * (len(bars) != 20 or len(marks) != 20)
    bad += ["M not under turns 15 20 25 30"] * ([i for i, c in enumerate(marks) if c == "M"] != [4, 9, 14, 19])
    bad += ["last bar is not the tallest"] * (bars[-1] != "█" or bars[0] == "█")
    short = spark([(5, False), (10, True)])
    bad += ["short history not padded to 20"] * (len(short[0]) != 20 or len(short[1]) != 20)
    here.write_text("turn,tokens,tag,session\n1,900,-,old\n1,10,META,new\n", encoding="utf-8")
    bad += ["an older session's turns drawn"] * (rows(here) != [(10, True)])
    bad += ["rows from a missing file"] * (main([str(here) + "x"]) != 1)
    for item in bad:
        print("  " + item)
    print("meter.spark FAILED" if bad else "meter.spark OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
