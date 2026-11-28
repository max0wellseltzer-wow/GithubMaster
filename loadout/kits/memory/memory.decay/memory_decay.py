"""Which memory notes does nobody read? Every Read of a note is counted, so a cold note can be let go.

    PostToolUse hook for Read:  python -S -B .claude/hooks/memory_decay.py
    python .claude/hooks/memory_decay.py cold [<repo>] [--days N]     the notes not read in N days (default 60)
    python memory_decay.py --selftest

A memory that only grows costs more every session: the tiers loaded at start, the passages recall.focus searches,
the list a session scans. Notes are never edited (memory.base), and a note no session has opened in months is likely
dead weight, but nothing says which. This hook says: each Read of a file under a memory folder (the folders in
config/memory-types.txt, else memory/) adds one to that note's count and sets its last read date, in
.claude/memory-reads.json. `cold` lists the notes whose last read is older than N days, or that were never read and
are older than N days by their file date, least read first, with their counts. It moves and deletes nothing: what to
let go is Max's call, through memory.base (`add --replaces`) or by hand. Not counted: a note loaded at start by
memory.tiers, a passage recall.focus hands over, a note printed through the shell; so a tier can look cold and be in
use. nearest: memory.base `sweep` (a note past its own stale-after date); delta: here cold is measured by use, not
by a date the writer guessed. Cost every session: none; one hook process after every Read. Standard library only.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

DAYS = 60


def folders(root: Path) -> list[Path]:
    try:
        lines = (root / "config" / "memory-types.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    found = [root / line.split("=", 1)[1].strip() for line in lines if "=" in line and not line.lstrip().startswith("#")]
    return found or [root / "memory"]


def reply(told: dict, root: Path | None = None, today: str = "") -> None:
    if told.get("hook_event_name") != "PostToolUse" or told.get("tool_name") != "Read":
        return None
    root = Path(root or os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".").resolve()
    file = Path(str((told.get("tool_input") or {}).get("file_path") or ""))
    file = (file if file.is_absolute() else root / file).resolve()
    if file.suffix != ".md" or not any(file.is_relative_to(folder.resolve()) for folder in folders(root)):
        return None
    store = root / ".claude" / "memory-reads.json"
    try:
        counts = json.loads(store.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        counts = {}
    key = file.relative_to(root).as_posix()
    counts[key] = [counts.get(key, [0])[0] + 1, today or time.strftime("%Y-%m-%d")]
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps(counts, indent=0, sort_keys=True), encoding="utf-8")
    return None


def cold(root: Path, days: int = DAYS, now: float | None = None) -> list[tuple[str, int, str]]:
    """(note, reads, last read or 'never') for every note not read in `days`, least read first."""
    now = now or time.time()
    edge = time.strftime("%Y-%m-%d", time.localtime(now - days * 86400))
    try:
        counts = json.loads((root / ".claude" / "memory-reads.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        counts = {}
    out = []
    for folder in folders(root):
        for note in sorted(folder.rglob("*.md")) if folder.is_dir() else []:
            key = note.relative_to(root).as_posix()
            reads, last = counts.get(key, [0, ""])
            born = re.match(r"(\d{4}-\d{2}-\d{2})", note.name)
            old = born.group(1) < edge if born else note.stat().st_mtime < now - days * 86400
            if (last and last < edge) or (not last and old):
                out.append((key, reads, last or "never"))
    return sorted(out, key=lambda row: (row[1], row[2]))


def selftest() -> int:
    import tempfile
    bad, root = [], Path(tempfile.mkdtemp())
    (root / "config").mkdir()
    (root / "config" / "memory-types.txt").write_text("decision = memory/decisions\n", encoding="utf-8")
    notes = root / "memory" / "decisions"
    notes.mkdir(parents=True)
    for name in ("2020-01-01_old-unread.md", "2020-01-02_old-read-long-ago.md", "2020-01-03_old-read-today.md",
                 f"{time.strftime('%Y-%m-%d')}_new.md"):
        (notes / name).write_text("---\ntitle: x\n---\n", encoding="utf-8")
    def read(name, today=""):
        reply({"hook_event_name": "PostToolUse", "tool_name": "Read", "tool_input": {"file_path": str(notes / name)}}, root, today)
    read("2020-01-02_old-read-long-ago.md", "2020-02-01")
    read("2020-01-03_old-read-today.md")
    read("2020-01-03_old-read-today.md")
    reply({"hook_event_name": "PostToolUse", "tool_name": "Read", "tool_input": {"file_path": str(root / "README.md")}}, root)
    counts = json.loads((root / ".claude" / "memory-reads.json").read_text(encoding="utf-8"))
    bad += ["a read was not counted"] * (counts.get("memory/decisions/2020-01-03_old-read-today.md", [0])[0] != 2)
    bad += ["a file outside the memory was counted"] * ("README.md" in counts)
    found = [row[0].rsplit("/", 1)[1] for row in cold(root)]
    bad += ["a note never read was not called cold"] * ("2020-01-01_old-unread.md" not in found)
    bad += ["a note read long ago was not called cold"] * ("2020-01-02_old-read-long-ago.md" not in found)
    bad += ["a note read today was called cold"] * ("2020-01-03_old-read-today.md" in found)
    bad += ["a new note was called cold"] * any(name.endswith("_new.md") for name in found)
    bad += ["the least read did not come first"] * (found[:1] != ["2020-01-01_old-unread.md"])
    for item in bad:
        print("  " + item)
    print("MEMORY DECAY FAILED" if bad else "MEMORY DECAY OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["cold"]:
        rest = sys.argv[2:]
        days = int(rest[rest.index("--days") + 1]) if "--days" in rest else DAYS
        repo = next((a for a in rest if not a.startswith("--") and not a.isdigit()), os.environ.get("CLAUDE_PROJECT_DIR") or ".")
        rows = cold(Path(repo).resolve(), days)
        for note, reads, last in rows:
            print(f"{reads:>4} reads  last {last:<10}  {note}")
        print(f"{len(rows)} notes not read in {days} days." if rows else f"Every note was read in the last {days} days.")
        sys.exit(0)
    try:
        reply(json.loads(sys.stdin.read() or "{}"))
    except Exception:                                        # a count lost is nothing; the session goes on
        pass
    sys.exit(0)
