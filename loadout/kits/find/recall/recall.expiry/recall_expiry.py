"""SessionStart hook: names the notes whose `until:` date or commit has passed. With --drop, moves them to archive/.

    SessionStart hook:  python -S -B .claude/hooks/recall_expiry.py --hook     startup|clear: the expired, else silent
    python -S -B .claude/hooks/recall_expiry.py --drop                        moves the expired notes to archive/
    python recall_expiry.py --selftest

Card 214 (recall.expiry), bred from memory.decay (smooth fading) x memory.commitclock (exact commits): a note tied to a
date or a commit expires exactly, not by a fade. A line `until: YYYY-MM-DD` expires on the day after that date; a line
`until: <sha>` expires once that commit is in the checked-out history. A note with no `until` line is never touched.
Core only: --drop moves the file as it is; the note's links to it are not rewritten.
Cost every session: about 100 bytes per expired note, nothing when none has expired. Measured: not measured.
"""

from __future__ import annotations

import datetime
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

UNTIL = re.compile(r"^\s*until:\s*(\d{4}-\d{2}-\d{2}|[0-9a-f]{7,40})\s*$", re.M)
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def expiry_done(top: Path, value: str) -> bool:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return datetime.date.fromisoformat(value) < datetime.date.today()
    try:
        done = subprocess.run(["git", "merge-base", "--is-ancestor", value, "HEAD"], cwd=top, capture_output=True,
                              timeout=20)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def expiry_notes(top: Path) -> list[Path]:
    out = []
    for note in sorted(top.rglob("*.md")):
        if SKIP & set(note.relative_to(top).parts):
            continue
        hit = UNTIL.search(note.read_text(encoding="utf-8", errors="replace"))
        if hit and expiry_done(top, hit.group(1)):
            out.append(note)
    return out


def expiry_drop(top: Path, notes: list[Path]) -> list[str]:
    moved = []
    for note in notes:
        target = top / "archive" / note.relative_to(top)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(note), str(target))
        moved.append(target.relative_to(top).as_posix())
    return moved


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    notes = expiry_notes(top)
    if not notes:
        return None
    if "--drop" in sys.argv[1:]:
        return kit.context("SessionStart", "[recall] expired notes moved: " + ", ".join(expiry_drop(top, notes)))
    names = ", ".join(note.relative_to(top).as_posix() for note in notes)
    return kit.context("SessionStart", f"[recall] expired notes (past their until line): {names}")


def selftest() -> int:
    top = kit.sandbox()
    head = kit.git(top, "rev-parse", "HEAD").strip()
    (top / "old.md").write_text("until: 2020-01-01\nold fact\n", encoding="utf-8")
    (top / "live.md").write_text("until: 2999-01-01\nlive fact\n", encoding="utf-8")
    (top / "plain.md").write_text("no end line here\n", encoding="utf-8")
    (top / "sha.md").write_text(f"until: {head}\ntied to a commit\n", encoding="utf-8")
    names = sorted(n.name for n in expiry_notes(top))
    bad = ["an expired note was not named"] * ("old.md" not in names or "sha.md" not in names)
    bad += ["a live or untouched note was named"] * bool(set(names) & {"live.md", "plain.md"})
    said = reply({"cwd": str(top)})
    bad += ["no context was given for expired notes"] * (said is None)
    bad += ["the expired note was not shown as expired"] * (said is not None and "old.md" not in said["hookSpecificOutput"]["additionalContext"])
    bad += ["a folder with no expired note said something"] * (expiry_notes(Path(kit.sandbox())) != [])
    moved = expiry_drop(top, [top / "old.md"])
    bad += ["--drop did not move the expired note to archive/"] * (
        moved != ["archive/old.md"] or not (top / "archive" / "old.md").is_file() or (top / "old.md").exists())
    return kit.report("RECALL.EXPIRY", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
