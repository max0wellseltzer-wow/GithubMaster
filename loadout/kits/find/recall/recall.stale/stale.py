"""Lists old notes that fresh notes still link to: the stale notes that others depend on.

    python -S -B stale.py [repo]          the top 10 by fresh inbound links; prints nothing when there are none
    python -S -B stale.py --selftest      proves it on a temp folder; exit 0 means it works

Card 207 (recall.stale), bred from memory.clock (how old a note is) x memory.graph (which note links to which).
The costly stale note is the one that a fresh note still points at. A note is old at 60 days or more; a note is
fresh under 14 days; a link is a markdown link `](name.md)` or a wikilink `[[name]]`, matched by file stem.
Age is the file's mtime, so a fresh clone makes every note new and the list comes back empty there. Read only.
Cost every session: 0 at start; it runs when someone runs it. Measured: not measured.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
import time
from pathlib import Path

OLD, FRESH, TOP = 60, 14, 10
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}
LINK = re.compile(r"\]\(([^)\s#]+\.md)|\[\[([^\]|#]+)")


def stale_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.md") if not SKIP & set(p.relative_to(root).parts))


def stale_links(note: Path) -> set[str]:
    text = note.read_text(encoding="utf-8", errors="replace")
    return {Path((hit.group(1) or hit.group(2)).strip()).stem for hit in LINK.finditer(text)}


def stale_scan(root: Path, now: float | None = None) -> list[tuple[int, int, str]]:
    """(fresh inbound count, age in days, path) for each old note with a fresh note linking to it, most linked first."""
    now = time.time() if now is None else now
    days = {p: (now - p.stat().st_mtime) / 86400 for p in stale_files(root)}
    fresh_from: dict[str, set[str]] = {}
    for note, age in days.items():
        if age < FRESH:
            for stem in stale_links(note):
                fresh_from.setdefault(stem, set()).add(note.stem)
    rows = [(len(fresh_from.get(note.stem, ())), int(age), note.relative_to(root).as_posix())
            for note, age in days.items() if age >= OLD and fresh_from.get(note.stem)]
    return sorted(rows, reverse=True)


def selftest() -> int:
    root = Path(tempfile.mkdtemp())

    def put(name: str, text: str, age_days: float) -> None:
        note = root / name
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(text, encoding="utf-8")
        when = time.time() - age_days * 86400
        os.utime(note, (when, when))

    put("old/gone.md", "# gone\n", 90)
    put("old/lonely.md", "# lonely\n", 90)
    put("old/linker.md", "[[lonely]]\n", 90)          # an old note linking: does not count as fresh
    put("new/a.md", "see [gone](../old/gone.md)\n", 2)
    put("new/b.md", "see [[gone]]\n", 3)
    rows = stale_scan(root)
    bad = ["old/gone.md is not first with 2 fresh links"] * (not rows or rows[0][:1] != (2,) or rows[0][2] != "old/gone.md")
    bad += ["a note only old notes link to was listed"] * any(row[2] == "old/lonely.md" for row in rows)
    bad += ["a fresh note was listed"] * any(row[2].startswith("new/") for row in rows)
    bad += ["an empty folder listed something"] * bool(stale_scan(Path(tempfile.mkdtemp())))
    for item in bad:
        print("  " + item)
    print("recall.stale FAILED" if bad else "recall.stale OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    for count, days, path in stale_scan(root)[:TOP]:
        print(f"{path}  fresh_links={count}  age={days}d")
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv))
