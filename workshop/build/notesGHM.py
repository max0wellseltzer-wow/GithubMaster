"""notesGHM.py: leave a "this confused me" note on a file; gather the notes into doc-fix candidates. No tokens.

    python -B workshop/build/notesGHM.py leave FILE "what confused me" [--line N] [--who ID]
    python -B workshop/build/notesGHM.py gather [--min N]      per file: notes, distinct readers, a doc-fix candidate line
    python -B workshop/build/notesGHM.py --selftest

Reads: workshop/vaults/notes/*.txt (one JSON line a note), and each noted file's existence. Writes: leave appends one line
to workshop/vaults/notes/YYYY-MM-DD.txt (home line in workshop/maps/HOMES.txt); gather writes nothing.
A note is {t, who, file, line, text}; `who` is --who, else $CLAUDE_SESSION_ID, else "anon". FILE is stored relative to the
repo root, forward slashes; a file that does not exist is refused (a typo would hide a note). Notes are never edited
or deleted here: a fixed doc is shown by its notes being older than the file (git mtime), so gather marks a file
`since-edited` when the file changed after the newest note, and those drop to the bottom.
gather ranks by distinct readers (two sessions confused by one file is a stronger sign than one session twice), then by
notes. A candidate is a place to look, not a verdict: the note says a reader was confused, not that the file is wrong.
"""
import argparse
import json
import os
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTES = ROOT / "workshop" / "vaults" / "notes"


def notes_leave(folder: Path, root: Path, file: str, text: str, line: int = 0, who: str = "", now: str = "") -> dict:
    rel = Path(file).resolve().relative_to(root.resolve()).as_posix() if Path(file).is_absolute() else Path(file).as_posix()
    if not (root / rel).is_file():
        raise ValueError(f"no such file under the repo root: {rel}")
    if not text.strip():
        raise ValueError("a note needs words")
    t = now or datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    note = {"t": t, "who": who or os.environ.get("CLAUDE_SESSION_ID") or "anon", "file": rel, "line": line, "text": text.strip()}
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / f"{t[:10]}.txt", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(note) + "\n")
    return note


def notes_read(folder: Path) -> list[dict]:
    out = []
    for p in sorted(Path(folder).glob("*.txt")):
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def notes_gather(notes: list[dict], root: Path, minn: int = 1) -> list[str]:
    by = defaultdict(list)
    for n in notes:
        by[n["file"]].append(n)
    rows = []
    for f, ns in by.items():
        if len(ns) < minn:
            continue
        p = root / f
        newest = max(n["t"] for n in ns)
        edited = p.is_file() and datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%dT%H:%M:%S") > newest
        rows.append((edited, -len({n["who"] for n in ns}), -len(ns), f, ns))
    lines = []
    for edited, readers, count, f, ns in sorted(rows):
        lines.append(f"{f}: {-count} notes, {-readers} readers{', since-edited' if edited else ''}: candidate to reword")
        lines += [f"  {n['t'][:10]} {n['who']}{' line ' + str(n['line']) if n['line'] else ''}: {n['text']}" for n in ns]
    return lines or ["no notes"]


def selftest() -> int:
    with tempfile.TemporaryDirectory() as d:
        root, folder = Path(d) / "repo", Path(d) / "notes"
        (root / "docs").mkdir(parents=True)
        for name in ("a.md", "b.md"):
            (root / "docs" / name).write_text("x\n", encoding="utf-8")
        notes_leave(folder, root, "docs/a.md", "which step is first?", 3, "s1", "2000-01-01T00:00:00")
        notes_leave(folder, root, "docs/a.md", "same: order unclear", 0, "s2", "2000-01-02T00:00:00")
        notes_leave(folder, root, "docs/b.md", "what is a pocket?", 0, "s1", "2000-01-01T00:00:00")
        errs = []
        for f, t in (("docs/none.md", "x"), ("docs/a.md", "  ")):
            try:
                notes_leave(folder, root, f, t)
            except ValueError as e:
                errs.append(str(e))
        notes = notes_read(folder)
        days = len(list(folder.glob("*.txt")))
        out = notes_gather(notes, root)
        edited = notes_gather(notes, root, 2)
        os.utime(root / "docs" / "b.md", (0, 0))                       # b.md older than its note: still open
        later = notes_gather(notes, root)                              # a.md (written now) is newer than its notes
    ok = [("three notes in two day files", len(notes) == 3 and days == 2),
          ("a missing file and an empty note are refused", len(errs) == 2),
          ("two readers rank first", out[0].startswith("docs/a.md: 2 notes, 2 readers")),
          ("note text and line shown", any("line 3: which step is first?" in x for x in out)),
          ("--min drops a single note", len(edited) == 3 and not any(x.startswith("docs/b.md") for x in edited)),
          ("an edited file sinks and is marked", later[0].startswith("docs/b.md") and "since-edited" not in later[0]
                                               and "since-edited" in later[2])]
    for name, good in ok:
        print(("ok   " if good else "FAIL ") + name)
    return 0 if all(g for _, g in ok) else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="notes left on files")
    ap.add_argument("cmd", nargs="?", choices=["leave", "gather"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--line", type=int, default=0)
    ap.add_argument("--who", default="")
    ap.add_argument("--min", type=int, default=1)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.cmd == "leave" and len(a.rest) == 2:
        try:
            print(json.dumps(notes_leave(NOTES, ROOT, a.rest[0], a.rest[1], a.line, a.who)))
        except ValueError as e:
            print(f"refused: {e}", file=sys.stderr)
            return 1
        return 0
    if a.cmd == "gather":
        print("\n".join(notes_gather(notes_read(NOTES), ROOT, a.min)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
