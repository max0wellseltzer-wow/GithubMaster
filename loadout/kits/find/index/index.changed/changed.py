"""Is this file, or this tree, unchanged since it was last digested? One call answers. Card 024 (index.changed).

    python .claude/hooks/changed.py <path> [...]          one line a file: "unchanged|changed|new|gone <file>"; exit 1 if any is not unchanged
    python .claude/hooks/changed.py --mark <path> [...]   record the files as digested now (a folder: every file under it)
    python changed.py --index <index.md> <folder>         "missing: <note>" / "unindexed: <note>" lines, at most 10; nothing when clean; exit 1 when the index or the folder is not there
    python changed.py --lines <file>                      "lines A-B" for each 50-line chunk changed since the last --lines run
    python changed.py --selftest

Core only: front end over index.hash (digests.py), which keeps the table of content hashes across sessions in
.claude/digests.json (size and time first, a BLAKE2b hash of the bytes when those differ) under the job name
"changed". A folder answers for every file git lists under it; a path never marked is "new", never "unchanged".
Why: card 024, rests on the far parent bloon (a cross-session "unchanged since digested"). Floor: it never says
"unchanged" for a changed file; index.hash's own selftest checks that against git status, this one checks it on an
edit, a delete and a rewrite with the same bytes. Cost every session: 0 at start; one process a question.
Carries the index audit from index.stale and the changed line range from index.delta (folded 2026-12-18); both are
on-demand flags, no hook, so the cost is the same. --lines keeps chunk digests in .claude/changed_lines.json.
Measured: not measured. Dies if git's own status answers it as cheaply everywhere it is used.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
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


TOKEN = re.compile(r"[\w./-]+\.md\b")
CHUNK = 50


def audit(index: Path, folder: Path) -> list:
    """From index.stale: notes the index lists that are gone, and notes it does not list."""
    text = index.read_text(encoding="utf-8", errors="replace")          # no index: an error, never a clean audit
    if not folder.is_dir():
        raise NotADirectoryError(f"no folder at {folder}")
    listed, out = set(), []
    for token in TOKEN.findall(text):
        rel = os.path.normpath(token).replace("\\", "/")
        listed.add(rel)
        if not (folder / rel).is_file():
            out.append(f"missing: {rel}")
    for dirpath, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in sorted(files):
            rel = os.path.relpath(Path(dirpath, f), folder).replace("\\", "/")
            if f.endswith(".md") and Path(dirpath, f) != index and rel not in listed:
                out.append(f"unindexed: {rel}")
    return out[:10]


def line_ranges(top: Path, path: Path) -> list:
    """From index.delta: (first, last) line of each 50-line chunk that differs from the last call; the first call names all."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    new = [hashlib.sha256("\n".join(lines[i:i + CHUNK]).encode()).hexdigest() for i in range(0, len(lines), CHUNK)]
    store = top / ".claude" / "changed_lines.json"
    try:
        record = json.loads(store.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        record = {}
    key, old = str(path.resolve()), record.get(str(path.resolve()))
    if old is None:
        ranges = [(1, len(lines))] if lines else []
    else:
        ranges = [(i * CHUNK + 1, min(len(lines), (i + 1) * CHUNK)) for i, d in enumerate(new) if i >= len(old) or old[i] != d]
        if len(old) > len(new):
            ranges.append((max(len(lines), 1), max(len(lines), 1)))
    record[key] = new
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps(record), encoding="utf-8")
    return ranges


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
    (repo / "index.md").write_text("see [a](a.md) and ghost.md\n", encoding="utf-8")
    (repo / "a.md").write_text("x\n", encoding="utf-8")
    (repo / "b.md").write_text("y\n", encoding="utf-8")
    bad += ["--index audit wrong"] * (audit(repo / "index.md", repo) != ["missing: ghost.md", "unindexed: b.md"])
    for index, folder in (("gone.md", "."), ("index.md", "gone")):
        done = subprocess.run([sys.executable, "-B", __file__, "--index", index, folder], cwd=repo, capture_output=True, text=True, encoding="utf-8")
        bad += [f"--index {index} {folder} called clean what it could not read"] * (done.returncode != 1 or "nothing audited" not in done.stderr)
    big = repo / "big.txt"
    big.write_text("".join(f"row {n}\n" for n in range(1, 201)), encoding="utf-8")
    bad += ["first --lines run did not name the whole file"] * (line_ranges(repo, big) != [(1, 200)])
    bad += ["an unchanged file named a range"] * bool(line_ranges(repo, big))
    big.write_text(big.read_text(encoding="utf-8").replace("row 120\n", "edited\n"), encoding="utf-8")
    bad += ["a one-line edit did not give lines 101-150"] * (line_ranges(repo, big) != [(101, 150)])
    for item in bad:
        print("  " + item)
    print("CHANGED FAILED" if bad else "CHANGED OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["--index"] and len(args) == 3:
        try:
            print("\n".join(audit(Path(args[1]).resolve(), Path(args[2]).resolve())))
        except OSError as err:
            sys.exit(f"changed: nothing audited: {err}")
        sys.exit(0)
    if args[:1] == ["--lines"] and len(args) == 2:
        for first, last in line_ranges(Path.cwd(), Path(args[1])):
            print(f"lines {first}-{last}")
        sys.exit(0)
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
