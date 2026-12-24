"""SessionStart hook: prints the memory changelog rows dated after the last look, then moves the mark to today.

    SessionStart hook:  python -S -B .claude/hooks/recall_diffnote.py --hook     startup|clear: the new rows, else silent
    python recall_diffnote.py --selftest

Card 215 (recall.diffnote), bred from memory.changelog (dated rows of what changed) x recall.again (what was shown
before): a new session sees only what changed since it last looked, not the whole memory again. A changelog row is a
line `YYYY-MM-DD|item|field|old>new|reason` (memory.changelog's L2 form) found in any note. The mark is the date of the
last look, kept as JSON in <git folder>/scratch/seen_at.json. The first run only sets the mark and prints nothing,
since there is no earlier look to compare with. The mark is a day, not a time: a row written today is shown tomorrow.
Core only: no changelog file is read, only rows in notes. Prints at most 6 rows, 400 bytes.
Cost every session: under 400 bytes at start; one note scan. Measured: not measured.
"""

from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MARK = "scratch/seen_at.json"
ROW = re.compile(r"^(\d{4}-\d{2}-\d{2})\|.+$")
SHOW, CAP = 6, 400
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def diffnote_rows(top: Path) -> list[tuple[str, str]]:
    rows = []
    for note in sorted(top.rglob("*.md")):
        if SKIP & set(note.relative_to(top).parts):
            continue
        for line in note.read_text(encoding="utf-8", errors="replace").splitlines():
            hit = ROW.match(line.strip())
            if hit:
                rows.append((hit.group(1), line.strip()))
    return rows


def diffnote_text(top: Path) -> str:
    mark = kit.load(top, MARK, "")
    kit.save(top, MARK, datetime.date.today().isoformat())
    if not mark:
        return ""
    new = sorted(row for row in diffnote_rows(top) if row[0] > mark)
    if not new:
        return ""
    lines = [f"[recall] memory changed since {mark}:"] + [line for _, line in new[-SHOW:]]
    if len(new) > SHOW:
        lines.append(f"... and {len(new) - SHOW} more in the changelog")
    return "\n".join(lines).encode("utf-8")[:CAP].decode("utf-8", errors="ignore")


def reply(ev: dict) -> dict | None:
    text = diffnote_text(kit.root(ev))
    return kit.context("SessionStart", text) if text else None


def selftest() -> int:
    top = kit.sandbox()
    (top / "changelog.md").write_text("2000-01-01|budget|value|1>2|old change\n2001-02-01|budget|value|2>3|new change\n",
                                      encoding="utf-8")
    bad = ["the first run printed something without a mark"] * (diffnote_text(top) != "")
    kit.save(top, MARK, "2000-06-01")
    said = diffnote_text(top)
    bad += ["the row after the mark was not shown"] * ("2001-02-01|budget" not in said)
    bad += ["a row from before the mark was shown"] * ("2000-01-01|budget" in said)
    bad += ["a second look with nothing new said something"] * (diffnote_text(top) != "")
    return kit.report("RECALL.DIFFNOTE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
