"""Which memory notes does nobody read? Every Read of a note is counted, so a cold note can be let go.

    PostToolUse hook for Read:  python -S -B .claude/hooks/memory_decay.py
    python .claude/hooks/memory_decay.py cold [<repo>] [--days N]     the notes not read in N days (default 60)
    python .claude/hooks/memory_decay.py archive [<repo>] [--days N]  move those notes out of every loaded place
    python .claude/hooks/memory_decay.py unarchive [<repo>]           put every archived note back where it was
    python memory_decay.py --selftest

A memory that only grows costs more every session: the tiers loaded at start, the passages recall.focus searches,
the list a session scans. Notes are never edited (memory.base), and a note no session has opened in months is likely
dead weight, but nothing says which. This hook says: each Read of a file under a memory folder (the folders in
config/memory-types.txt, else memory/) adds one to that note's count and sets its last read date, in
.claude/memory-reads.json. `cold` lists the notes whose last read is older than N days, or that were never read and
are older than N days by their file date, least read first, with their counts. `cold` moves and deletes nothing.
`archive` is the step after, run by hand when Max says so: it moves those notes to .claude/memory-archive/, under the
same path they had, and lists each move in .claude/memory-archive/moves.json. Not inside the memory folder: recall.focus
reads every file of a folder .claude/recall.json names, and memory.base lists every note under a memory folder, so a
note kept there would still be loaded. Nothing is deleted; `unarchive` moves every listed note back (a note whose old
place holds a file again stays where it is, and is said). Not counted: a note loaded at start by
memory.tiers, a passage recall.focus hands over, a note printed through the shell; so a tier can look cold and be in
use. Where recall.cited is installed, `cold` also says how many of the sessions that read a note used it in their last
reply, and lists apart the notes read in UNUSED or more sessions and used in none (they are not cold: archive leaves
them, and a person judges them). nearest: memory.base `sweep` (a note past its own stale-after date); delta: here cold is measured by use, not
by a date the writer guessed. Cost every session: none; one hook process after every Read. Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

DAYS = 60
UNUSED = 3          # sessions that read a note, none of which used it, before the note is named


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


def used(root: Path) -> dict[str, tuple[int, int]]:
    """{note: (sessions that read it, sessions whose last reply used it)}, from recall.cited's log in the git folder. It
    writes a line at every reply's end, so a session counts once, as used when any of its lines says so."""
    try:
        found = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=root, capture_output=True, text=True).stdout.strip()
        rows = ((Path(found) if found else root / ".claude") / "scratch" / "cited.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    by_note: dict[str, dict] = {}
    for row in rows:
        try:
            line = json.loads(row)
            notes = line["notes"].items()
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        for note, was in notes:
            sessions = by_note.setdefault(note, {})
            sessions[line.get("session")] = bool(was) or sessions.get(line.get("session"), False)
    return {note: (len(sessions), sum(sessions.values())) for note, sessions in by_note.items()}


def cold_lines(root: Path, days: int = DAYS) -> list[str]:
    """What `cold` prints: the cold notes, then the notes read again and again and never used."""
    rows, uses = cold(root, days), used(root)
    out = [f"{reads:>4} reads  last {last:<10}  {note}" + (f"  (used by {uses[note][1]} of {uses[note][0]} sessions)" if note in uses else "")
           for note, reads, last in rows]
    kept = sum(1 for folder in folders(root) if folder.is_dir() for _ in folder.rglob("*.md"))
    out.append(f"{len(rows)} notes not read in {days} days." if rows else "no memory notes here: nothing was looked at" if not kept else
               f"None of {kept} notes is cold: each was read, or is younger than {days} days.")
    idle = sorted((-read, note) for note, (read, cited) in uses.items() if read >= UNUSED and not cited and (root / note).is_file())
    if idle:
        out += [f"Read in {UNUSED} or more sessions and used in no last reply (not cold; judge them yourself):"]
        out += [f"{-read:>4} sessions  {note}" for read, note in idle]
    return out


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


ARCHIVE = Path(".claude") / "memory-archive"


def archive(root: Path, days: int = DAYS, now: float | None = None) -> list[str]:
    """Move every cold note to .claude/memory-archive/<its path>; list the moves. Returns the notes moved."""
    store = root / ARCHIVE / "moves.json"
    try:
        moves = json.loads(store.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        moves = []
    moved = []
    for note, _reads, _last in cold(root, days, now):
        to, n = root / ARCHIVE / note, 1
        while to.exists():          # an earlier archived note of that name: never written over (it was the user's)
            to, n = root / ARCHIVE / f"{note}.{n}", n + 1
        to.parent.mkdir(parents=True, exist_ok=True)
        (root / note).replace(to)
        moves.append({"note": note, "moved": time.strftime("%Y-%m-%d"), "stored": to.relative_to(root / ARCHIVE).as_posix()})
        moved.append(note)
    if moved:
        store.write_text(json.dumps(moves, indent=1), encoding="utf-8")
    return moved


def unarchive(root: Path) -> tuple[list[str], list[str]]:
    """Move every archived note back. Returns (put back, left because its old place holds a file again)."""
    store = root / ARCHIVE / "moves.json"
    try:
        moves = json.loads(store.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], []
    back, left, keep = [], [], []
    for move in moves:
        at, home = root / ARCHIVE / move.get("stored", move["note"]), root / move["note"]
        if not at.is_file():
            continue
        if home.exists():
            left.append(move["note"])
            keep.append(move)
            continue
        home.parent.mkdir(parents=True, exist_ok=True)
        at.replace(home)
        back.append(move["note"])
    store.write_text(json.dumps(keep, indent=1), encoding="utf-8")
    return back, left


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
    bad += ["a folder with no notes was told every note was read"] * (cold_lines(root / "memory" / "nothing here") != ["no memory notes here: nothing was looked at"])
    bad += ["use was told with no log of it"] * any("used" in line for line in cold_lines(root))
    log = root / ".claude" / "scratch" / "cited.jsonl"           # recall.cited's, where there is no git folder
    log.parent.mkdir()
    long_ago, today = "memory/decisions/2020-01-02_old-read-long-ago.md", "memory/decisions/2020-01-03_old-read-today.md"
    log.write_text("".join(json.dumps({"session": s, "at": "2026-12-01", "notes": n}) + "\n" for s, n in (
        ("a", {long_ago: True, today: False}), ("a", {long_ago: False, today: False}), ("b", {long_ago: False, today: False}),
        ("c", {today: False, "memory/gone.md": False}))) + "broken\n[1]\n", encoding="utf-8")
    bad += [f"use was counted as {used(root)}"] * (used(root).get(long_ago) != (2, 1) or used(root).get(today) != (3, 0))
    said = cold_lines(root)
    bad += [f"cold said {said}"] * (not any(long_ago in line and "used by 1 of 2 sessions" in line for line in said)
                                    or not said[-1].endswith(today) or "3 sessions" not in said[-1] or any("gone.md" in line for line in said))
    moved = archive(root)
    bad += ["archive did not move every cold note"] * (len(moved) != len(found))
    bad += ["an archived note is still in the memory folder"] * any((root / note).exists() for note in moved)
    bad += ["an archived note is not in .claude/memory-archive"] * (not all((root / ARCHIVE / n).is_file() for n in moved))
    bad += ["a note read today was archived"] * (not (notes / "2020-01-03_old-read-today.md").is_file())
    bad += ["cold still names an archived note"] * bool(cold(root))
    (notes / "2020-01-01_old-unread.md").write_text("a new note in the old place\n", encoding="utf-8")
    back, left = unarchive(root)
    bad += ["unarchive did not put a note back"] * ((notes / "2020-01-02_old-read-long-ago.md").is_file() is False)
    bad += ["unarchive overwrote a file in a note's old place"] * (
        (notes / "2020-01-01_old-unread.md").read_text(encoding="utf-8") != "a new note in the old place\n")
    bad += ["a note left in the archive was not said"] * (left != ["memory/decisions/2020-01-01_old-unread.md"])
    twin = notes / "2020-01-02_old-read-long-ago.md"       # put back above; archive it, write a new note of that name, archive again
    twin.write_text("FIRST\n", encoding="utf-8")
    archive(root)
    twin.write_text("SECOND\n", encoding="utf-8")
    old = root / ".claude"      # age it: its read count says last read long ago
    json.dump({"memory/decisions/2020-01-02_old-read-long-ago.md": [1, "2020-02-01"]}, (old / "r.json").open("w"))
    (old / "memory-reads.json").write_text((old / "r.json").read_text(), encoding="utf-8")
    archive(root)
    kept = sorted(p.read_text(encoding="utf-8") for p in (root / ARCHIVE).rglob("2020-01-02_old-read-long-ago.md*"))
    bad += ["archiving a second note of the same name wrote over the first"] * (kept != ["FIRST\n", "SECOND\n"])
    unarchive(root)
    bad += ["unarchive did not put back a note stored under a numbered name"] * (twin.read_text(encoding="utf-8") not in ("FIRST\n", "SECOND\n"))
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
        print("\n".join(cold_lines(Path(repo).resolve(), days)))
        sys.exit(0)
    if sys.argv[1:2] in (["archive"], ["unarchive"]):
        rest = sys.argv[2:]
        days = int(rest[rest.index("--days") + 1]) if "--days" in rest else DAYS
        repo = Path(next((a for a in rest if not a.startswith("--") and not a.isdigit()),
                         os.environ.get("CLAUDE_PROJECT_DIR") or ".")).resolve()
        if sys.argv[1] == "archive":
            moved = archive(repo, days)
            for note in moved:
                print(f"archived  {note}")
            print(f"{len(moved)} notes moved to {ARCHIVE.as_posix()}/; `unarchive` puts them back.")
        else:
            back, left = unarchive(repo)
            for note in back:
                print(f"put back  {note}")
            for note in left:
                print(f"left      {note}  (its old place holds a file again)")
            print(f"{len(back)} notes put back.")
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        reply(event)
    except Exception:                                        # a count lost is nothing; the session goes on
        pass
    sys.exit(0)
