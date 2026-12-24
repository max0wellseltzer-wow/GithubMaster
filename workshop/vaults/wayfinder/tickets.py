"""Ticket numbers on a wayfinder map: the next free one, and a check that no new number is shared by two topics.

    python workshop/vaults/wayfinder/tickets.py next [<map>]     the next free number (default map: first-whole-preset)
    python workshop/vaults/wayfinder/tickets.py --check           exit 1 when a number not in KNOWN holds two topics
    python workshop/vaults/wayfinder/tickets.py --selftest

A ticket is a file or folder named `<number>-<slug>` in a map's folder. One topic may have several entries: its .md,
its .findings.md, a folder of the same slug. Two topics sharing a number is a collision: sessions working at once
each took the next number they saw (22, 23, 24, 25 and 26 each hold two or more topics; ticket 36-eight-tasks counted them).
Take the number from `next` on the newest master (git fetch first) right before the ticket is written, and land it on
master soon: a number pushed only to a branch claims nothing (ticket 36-eight-tasks took 36 that way, and another
ticket 36 was merged meanwhile; names are frozen, so both stay). On a merge conflict, run `next` again on the merged files and renumber. KNOWN freezes the collisions
that were already there on 2026-12-04, so only new ones fail. Standard library only; reads file names, nothing else.
"""
from __future__ import annotations

import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT = "first-whole-preset"
# numbers that already held two or more topics on 2026-12-04 (two sessions' tickets each): not renumbered, since
# rows, presets and other tickets cite them by number and slug
KNOWN = {"first-whole-preset": {"01", "02", "05", "10", "11", "19", "21", "22", "23", "24", "25", "26", "36"}}
ENTRY = re.compile(r"^(\d+)-(.+?)(\.findings)?(\.md)?$")


def topics(folder: Path) -> dict:
    """{number: {topic slug}} for one map's folder."""
    found = defaultdict(set)
    for path in folder.iterdir():
        got = ENTRY.match(path.name)
        if got:
            found[got.group(1)].add(got.group(2))
    return found


def next_number(folder: Path) -> str:
    numbers = [int(n) for n in topics(folder)]
    width = max((len(n) for n in topics(folder)), default=2)
    return str(max(numbers, default=0) + 1).zfill(width)


def collisions(folder: Path, known: set) -> list[str]:
    return [f"{folder.name}: ticket {n} holds {len(slugs)} topics: {', '.join(sorted(slugs))}"
            for n, slugs in sorted(topics(folder).items()) if len(slugs) > 1 and n not in known]


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name in ("01-usage.md", "01-usage.findings.md", "02-cards.md", "02-cards", "09-x.md", "VAULT.md"):
            (folder / name).mkdir() if "." not in name else (folder / name).write_text("x", encoding="utf-8")
        bad += [f"next was {next_number(folder)}, not 10"] * (next_number(folder) != "10")
        bad += ["one topic's entries were counted as two"] * bool(collisions(folder, set()))
        (folder / "09-other.md").write_text("x", encoding="utf-8")
        bad += ["two topics on 09 were not caught"] * (len(collisions(folder, set())) != 1)
        bad += ["a known collision was reported"] * bool(collisions(folder, {"09"}))
    for line in bad:
        print("  " + line)
    print("TICKETS FAILED" if bad else "TICKETS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["next"]:
        print(next_number(HERE / (args[1] if len(args) > 1 else DEFAULT)))
        sys.exit(0)
    if args == ["--check"]:
        found = [line for map_ in sorted(p for p in HERE.iterdir() if p.is_dir()) for line in collisions(map_, KNOWN.get(map_.name, set()))]
        print("\n".join(found) or "TICKETS OK: no new number holds two topics")
        sys.exit(1 if found else 0)
    print(__doc__)
    sys.exit(2)
