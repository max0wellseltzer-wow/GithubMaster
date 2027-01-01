"""SessionStart hook: prints the memory changelog rows added since the last look, then moves the mark to now.

    SessionStart hook:  python -S -B .claude/hooks/recall_diffnote.py --hook     startup|clear: the new rows, else silent
    python recall_diffnote.py --selftest

Card 215 (recall.diffnote), bred from memory.changelog (dated rows of what changed) x recall.again (what was shown
before): a new session sees only what changed since it last looked, not the whole memory again. A changelog row is a
line `YYYY-MM-DD|item|field|old>new|reason` (memory.changelog's L2 form; its tool writes `YYYY-MM-DDThh:mm:ss|`) found in
any note. The mark is the day of the last look and the rows of that day already there, kept as JSON in <git
folder>/scratch/seen_at.json: a row written later that same day is new to the next look. The first run only sets the
mark and prints nothing, since there is no earlier look to compare with.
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
ROW = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:T[\d:.]+(?:Z|[+-][\d:]+)?)?\|.+$")
SHOW, CAP = 6, 400
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def diffnote_rows(top: Path) -> list[tuple[str, str]]:
    rows = []
    for note in sorted(top.rglob("*.md")):
        if SKIP & set(note.relative_to(top).parts) or not note.is_file():      # a link to a note that is gone
            continue
        for line in note.read_text(encoding="utf-8", errors="replace").splitlines():
            hit = ROW.match(line.strip())
            if hit:
                rows.append((hit.group(1), line.strip()))
    return rows


def diffnote_text(top: Path) -> str:
    kept = kit.load(top, MARK, {}) or {"day": kit.load(top, MARK, ""), "seen": []}     # a bare day: an older copy's mark
    mark, seen = str(kept.get("day") or ""), set(kept.get("seen") or [])
    today, rows = datetime.date.today().isoformat(), diffnote_rows(top)
    kit.save(top, MARK, {"day": today, "seen": [line for day, line in rows if day >= today]})
    if not mark:
        return ""
    new = sorted(row for row in rows if row[0] >= mark and row[1] not in seen)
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
    day = datetime.date.today().isoformat()
    with (top / "changelog.md").open("a", encoding="utf-8") as log:
        log.write(f"{day}T06:41:00|port|value|80>81|written by changelog.py\n{day}|host|value|a>b|written by hand today\n")
    said = diffnote_text(top)
    bad += [f"rows written later on the day of the last look were not shown: {said!r}"] * ("|port|" not in said or "|host|" not in said)
    bad += ["a row already shown today was shown again"] * (diffnote_text(top) != "")
    return kit.report("RECALL.DIFFNOTE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
