"""practice_rows.py - keep the owner's practice table honest: check its rows, or plan one new row.

    python3 -B practice_rows.py check <practices/README.md>                         # exit 1 on any bad row
    python3 -B practice_rows.py add <README> "<about>" "<owner's words>" <YYYY-MM-DD>          # dry run: prints the row
    python3 -B practice_rows.py add <README> "<about>" "<owner's words>" <YYYY-MM-DD> --write  # appends it
    python3 -B practice_rows.py --selftest

A row is `| About | "Owner's words" | YYYY-MM-DD |`. The owner's words must sit inside double quotes, and the date is ISO. A `†` after the
date marks a row copied from another note (kept as written). Rows are only appended, never edited here.
The words are checked for shape only: that they are the owner's exact words is the owner's to confirm.
Standard library only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROW = re.compile(r"^\|\s*(?P<about>[^|]+?)\s*\|\s*(?P<words>[^|]+?)\s*\|\s*(?P<date>\d{4}-\d{2}-\d{2})\s*(?P<mark>[†‡§])?\s*\|\s*$")


def faults(lines: list[str]) -> list[str]:
    bad = []
    for number, line in enumerate(lines, 1):
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        if line.startswith("| About"):
            continue
        found = ROW.match(line)
        if not found:
            bad.append(f"line {number}: not a three-cell row: {line[:70]}")
        elif '"' not in found.group("words"):
            bad.append(f"line {number}: the owner's words are not in quotes")
    return bad


def new_row(about: str, words: str, date: str) -> str:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise SystemExit("REFUSED: the date must be YYYY-MM-DD")
    if '"' not in words or "|" in words or "|" in about:
        raise SystemExit("REFUSED: the owner's words must hold double quotes and no |")
    return f"| {about} | {words} | {date} |"


def selftest() -> int:
    table = ["| About | Max's words | Date |", "|---|---|---|", '| Tests | "no weak tests" | 2026-11-16 † |', '| Cost | "x" | 2026-12-02 ‡ |']
    problems = [] if faults(table) == [] else [f"good table flagged: {faults(table)}"]
    problems += [] if faults(["| Tests | no quotes | 2026-11-16 |"]) else ["unquoted words not flagged"]
    problems += [] if faults(['| Yes | Yes, to "x" | 2026-11-16 |']) == [] else ["a row quoting part of the words was flagged"]
    problems += [] if faults(["| Tests | \"x\" | 16 Nov |"]) else ["bad date not flagged"]
    problems += [] if new_row("Tests", '"ok"', "2026-11-28") == '| Tests | "ok" | 2026-11-28 |' else ["row shape wrong"]
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2:
        print(__doc__)
        return 0
    path = Path(argv[1])
    if argv[0] == "check":
        bad = faults(path.read_text(encoding="utf-8").splitlines())
        print("\n".join(bad) or "rows: ok")
        return 1 if bad else 0
    if argv[0] == "add" and len(argv) >= 5:
        row = new_row(argv[2], argv[3], argv[4])
        print("PLANNED: " + row)
        if "--write" in argv:
            text = path.read_text(encoding="utf-8")
            path.write_text(text.rstrip("\n") + "\n" + row + "\n", encoding="utf-8")
            print(f"WRITTEN: {path}")
        else:
            print("NOT WRITTEN: dry run; add --write after the owner says yes")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
