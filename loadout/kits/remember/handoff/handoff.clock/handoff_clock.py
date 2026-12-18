"""handoff.clock: rewrites relative day words in a handoff to calendar dates, using the file's own date.

Card 260, bred from sleep.handoff x calendar parsing.

    python -S -B handoff_clock.py HANDOFF.md [--date YYYY-MM-DD]     rewrites the file in place, prints each change
    python -S -B handoff_clock.py --selftest

Words: today, tomorrow, yesterday, "last week" (minus 7 days), "next week" (plus 7). The base date is --date when
given, else the file's modification date, which is when the handoff was written. Only those words change: the diff
shows no other byte. Why: a handoff written "tomorrow" is wrong the next day. Grafted from sleep.handoff (the handoff)
and calendar parsing (far: a date parser turns words into dates). Install: install.py <repo> copies this file to
.claude/hooks/ and calls it by hand; it is never a hook.
Cost every session: 0 at start; nothing runs unless someone runs it.
Measured: not measured. Dies if handoffs already use absolute dates.
"""

from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

WORDS = [
    (re.compile(r"\btoday\b", re.IGNORECASE), 0),
    (re.compile(r"\btomorrow\b", re.IGNORECASE), 1),
    (re.compile(r"\byesterday\b", re.IGNORECASE), -1),
    (re.compile(r"\blast week\b", re.IGNORECASE), -7),
    (re.compile(r"\bnext week\b", re.IGNORECASE), 7),
]


def clock(text: str, base: datetime.date) -> tuple[str, list]:
    """The text with each day word replaced by its date from base; and the changes as (line number, word, date)."""
    out, changes = [], []
    for number, line in enumerate(text.splitlines(keepends=True), start=1):
        for pattern, days in WORDS:
            def swap(found, days=days, number=number):
                when = (base + datetime.timedelta(days=days)).isoformat()
                changes.append((number, found.group(0), when))
                return when
            line = pattern.sub(swap, line)
        out.append(line)
    return "".join(out), changes


def rewrite_file(path: Path, base: datetime.date | None = None) -> list:
    """Rewrites path in place; returns the changes. A file that is not there raises SystemExit."""
    if not path.is_file():
        raise SystemExit(f"REFUSED: {path} is not a file.")
    if base is None:
        base = datetime.date.fromtimestamp(path.stat().st_mtime)
    before = path.read_text(encoding="utf-8")
    after, changes = clock(before, base)
    if changes:
        path.write_text(after, encoding="utf-8")
    return changes


def selftest() -> int:
    import tempfile
    bad = []
    base = datetime.date(2026, 12, 4)
    text, changes = clock("Tomorrow we ship. Last week was slow.\nNo day here.\n", base)
    bad += ["tomorrow not dated"] * ("2026-12-05 we ship" not in text)
    bad += ["last week not minus 7"] * ("2026-11-27 was slow" not in text)
    bad += ["changes not listed"] * ([c[0] for c in changes] != [1, 1])
    bad += ["a line with no day word changed"] * ("No day here.\n" not in text)
    same, none = clock("Nothing to date.\n", base)
    bad += ["spoke about a file with no day word"] * (none or same != "Nothing to date.\n")
    folder = Path(tempfile.mkdtemp())
    note = folder / "HANDOFF.md"
    note.write_text("Yesterday fixed it. Today: tests.\n", encoding="utf-8")
    rewrite_file(note, base)
    bad += ["file not rewritten with its date"] * (note.read_text(encoding="utf-8") != "2026-12-03 fixed it. 2026-12-04: tests.\n")
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("HANDOFF CLOCK FAILED" if bad else "HANDOFF CLOCK OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        raise SystemExit("usage: handoff_clock.py HANDOFF.md [--date YYYY-MM-DD]")
    when = None
    if "--date" in sys.argv:
        when = datetime.date.fromisoformat(sys.argv[sys.argv.index("--date") + 1])
    for number, word, date in rewrite_file(Path(sys.argv[1]), when):
        print(f"line {number}: '{word}' -> {date}")
