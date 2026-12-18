"""Is this file, or this tree, unchanged since it was last digested? One call answers. Card 024 (index.changed).

    python .claude/hooks/changed.py <path> [...]          one line a file: "unchanged|changed|new|gone <file>"; exit 1 if any is not unchanged
    python .claude/hooks/changed.py --mark <path> [...]   record the files as digested now (a folder: every file under it)
    python changed.py --selftest

Core only: front end over index.hash (digests.py), which keeps the table of content hashes across sessions in
.claude/digests.json (size and time first, a BLAKE2b hash of the bytes when those differ) under the job name
"changed". A folder answers for every file git lists under it; a path never marked is "new", never "unchanged".
Why: card 024, rests on the far parent bloon (a cross-session "unchanged since digested"). Floor: it never says
"unchanged" for a changed file; index.hash's own selftest checks that against git status, this one checks it on an
edit, a delete and a rewrite with the same bytes. Cost every session: 0 at start; one process a question.
Measured: not measured. Dies if git's own status answers it as cheaply everywhere it is used.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece("index.hash"))] if LOADOUT else [])
import digests  # noqa: E402

JOB = "changed"


def ask(repo: Path, paths: list) -> list:
    """(word, file) for every file the paths name or hold: unchanged, changed, new or gone."""
    top = digests.top(repo)
    moved = dict((rel, what) for what, rel in digests.changed(top, JOB))
    out = []
    for given in paths:
        rel = Path(given).as_posix().rstrip("/") if not Path(given).is_absolute() else Path(given).resolve().relative_to(top.resolve()).as_posix()
        now = digests.listed(top)
        hold = [f for f in sorted(set(now) | set(moved)) if f == rel or f.startswith(rel + "/")] if rel not in ("", ".") else sorted(set(now) | set(moved))
        out += [(moved.get(f, "unchanged"), f) for f in hold] or [("new", rel)]
    return out


def mark(repo: Path, paths: list) -> int:
    top = digests.top(repo)
    names = [f for f, in ((rel,) for _, rel in ask(repo, paths)) if f in digests.listed(top)]
    return digests.mark(top, JOB, names or None) if names else 0


def selftest() -> int:
    repo, bad = Path(tempfile.mkdtemp(prefix="changed-")), []
    run = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True)  # noqa: E731
    run("init", "-q")
    for name in ("a.txt", "b.txt"):
        (repo / name).write_text("one\n", encoding="utf-8")
    run("add", ".")
    word = lambda *p: dict((f, w) for w, f in ask(repo, list(p)))  # noqa: E731
    bad += ["a never-marked file is not new"] * (word("a.txt") != {"a.txt": "new"})
    mark(repo, ["."])
    bad += ["marked files are not unchanged"] * (word("a.txt", "b.txt") != {"a.txt": "unchanged", "b.txt": "unchanged"})
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    bad += ["an edited file is called unchanged"] * (word("a.txt").get("a.txt") != "changed")
    bad += ["the other file stopped being unchanged"] * (word("b.txt").get("b.txt") != "unchanged")
    (repo / "b.txt").write_text("one\n", encoding="utf-8")
    bad += ["a file rewritten with its own bytes is called changed"] * (word("b.txt").get("b.txt") != "unchanged")
    (repo / "b.txt").unlink()
    bad += ["a deleted file is not gone"] * (word(".").get("b.txt") != "gone")
    mark(repo, ["a.txt"])
    bad += ["marking one file did not clear it"] * (word("a.txt").get("a.txt") != "unchanged")
    for item in bad:
        print("  " + item)
    print("CHANGED FAILED" if bad else "CHANGED OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if not args or args == ["--mark"]:
        sys.exit("usage: changed.py [--mark] <path> [...]")
    try:
        if args[0] == "--mark":
            print(f"marked {mark(Path.cwd(), args[1:])} files")
            sys.exit(0)
        rows = ask(Path.cwd(), args)
    except (OSError, ValueError, SystemExit) as err:
        sys.exit(f"changed: {err}")
    print("\n".join(f"{w} {f}" for w, f in rows))
    sys.exit(0 if all(w == "unchanged" for w, _ in rows) else 1)
