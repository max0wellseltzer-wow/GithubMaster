"""Which files hold these words: a trigram index of a git repository, answered as paths. Standard library only.

    python .claude/hooks/trigram_index.py build [repo]           # writes graphify-out/trigrams.sqlite, whole, each time
    python .claude/hooks/trigram_index.py update <folder>... # re-reads only those top-level folders ("root" = top-level files)
    python .claude/hooks/trigram_index.py find [--repo R] [-n N] <words>

build reads every text file git tracks that is CAP bytes or less (a symbolic link is not followed) and stores,
for each run of three characters inside a word (lower case), the files that hold it. No positions are kept: the
index says which files, never where.
find takes each query word that has such a run, intersects the file lists of its rarest trigrams (RAREST of them;
a word with a trigram no file holds is in no file), then opens those few candidates and keeps the ones that really
hold the word. It prints the files holding the most query words first (then the rarer word), one path a line:
paths only, never a line of a file. Exit 1 when nothing is found and 2 on an error (no index, no usable word), as
grep does. A very common word has many candidates and is slow to check.
The index does not follow edits: a file changed since the build is checked as it now is, a new one is not seen.
Carries the per-directory dirty rebuild from index.shard (folded 2026-12-18): update re-reads only the named top-level
folders and leaves every other file's entries as built. Costs the same: nothing at start.
"""

import argparse
import array
import collections
import os
import sqlite3
import subprocess
import sys
import time
import zlib
from pathlib import Path

CAP = 200_000         # bytes: a tracked file larger than this is not indexed
RAREST = 12           # query trigrams looked up, the rarest first
OUT = "graphify-out/trigrams.sqlite"


def flat(text: str) -> str:
    return " ".join(text.lower().split())


def trigrams(text: str) -> set:
    text = flat(text)
    return {t for t in (text[i:i + 3] for i in range(len(text) - 2)) if " " not in t}


def real(repo: Path, rel: str) -> Path:
    """The file on disk for a utf-8 path git printed: 2026-12-04, where the file-system encoding is ASCII (LC_ALL=C) the str itself cannot be opened."""
    return repo / os.fsdecode(rel.encode("utf-8"))


def build(repo: Path) -> tuple:
    """Index the repo; returns (files indexed, the index file)."""
    repo = Path(repo).resolve()
    listed = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True)
    if listed.returncode:
        raise SystemExit(f"trigram_index: {repo} is not a git repository; nothing written")
    paths, held = [], {}
    for rel in filter(None, listed.stdout.decode("utf-8", "replace").split("\0")):
        try:
            if real(repo, rel).is_symlink() or real(repo, rel).stat().st_size > CAP:
                continue
            data = real(repo, rel).read_bytes()
        except OSError:                                      # deleted, or a folder git tracks as one entry
            continue
        if b"\0" in data:                                    # not text
            continue
        for t in trigrams(data.decode("utf-8", "ignore")):
            held.setdefault(t, array.array("I")).append(len(paths))
        paths.append(rel)
    out = repo / OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    new = out.with_suffix(".new")
    new.unlink(missing_ok=True)
    db = sqlite3.connect(new)
    db.execute("CREATE TABLE files (id INTEGER PRIMARY KEY, path TEXT)")
    db.execute("CREATE TABLE tri (t TEXT PRIMARY KEY, n INTEGER, ids BLOB) WITHOUT ROWID")
    db.executemany("INSERT INTO files VALUES (?, ?)", enumerate(paths))
    db.executemany("INSERT INTO tri VALUES (?, ?, ?)", ((t, len(ids), zlib.compress(ids.tobytes())) for t, ids in held.items()))
    db.commit()
    db.close()
    os.replace(new, out)                                     # a reader never sees half an index
    return len(paths), out


def shard_of(rel: str) -> str:
    return rel.split("/")[0] if "/" in rel else "root"


def update(repo: Path, shards: list) -> int:
    """Re-index only the files in these top-level folders; returns the files now indexed."""
    repo = Path(repo).resolve()
    if not (repo / OUT).is_file():
        raise SystemExit("trigram_index: no index here; run: trigram_index.py build")
    listed = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True)
    db = sqlite3.connect(repo / OUT)
    old = dict(db.execute("SELECT id, path FROM files"))
    drop = {i for i, p in old.items() if shard_of(p) in shards}
    held = {}
    for t, ids in db.execute("SELECT t, ids FROM tri"):
        keep = array.array("I")
        keep.frombytes(zlib.decompress(ids))
        held[t] = array.array("I", (i for i in keep if i not in drop))
    nxt = max(old, default=-1) + 1
    new = {}
    for rel in filter(None, listed.stdout.decode("utf-8", "replace").split("\0")):
        if shard_of(rel) not in shards:
            continue
        try:
            if real(repo, rel).is_symlink() or real(repo, rel).stat().st_size > CAP:
                continue
            data = real(repo, rel).read_bytes()
        except OSError:
            continue
        if b"\0" in data:
            continue
        for t in trigrams(data.decode("utf-8", "ignore")):
            held.setdefault(t, array.array("I")).append(nxt)
        new[nxt] = rel
        nxt += 1
    db.execute("DELETE FROM files WHERE id IN (%s)" % ",".join(map(str, drop)) if drop else "DELETE FROM files WHERE 0")
    db.executemany("INSERT INTO files VALUES (?, ?)", new.items())
    db.execute("DELETE FROM tri")
    db.executemany("INSERT INTO tri VALUES (?, ?, ?)",
                   ((t, len(ids), zlib.compress(ids.tobytes())) for t, ids in held.items() if len(ids)))
    db.commit()
    count = db.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    db.close()
    return count


def find(repo: Path, words: list, top: int = 10) -> list:
    """The paths that hold the query's words, the files holding most of them first."""
    repo = Path(repo).resolve()
    if not (repo / OUT).is_file():
        raise SystemExit("trigram_index: no index here; run: trigram_index.py build")
    db = sqlite3.connect(repo / OUT)
    path = lambda i: db.execute("SELECT path FROM files WHERE id = ?", (i,)).fetchone()[0]  # noqa: E731
    texts, held = {}, collections.Counter()
    for word in {flat(word) for word in words}:
        rows = sorted(db.execute("SELECT n, ids FROM tri WHERE t = ?", (t,)).fetchone() or (0, b"") for t in trigrams(word))[:RAREST]
        if not rows or not rows[0][0]:
            continue
        maybe = set.intersection(*(set(array.array("I", zlib.decompress(ids))) for _, ids in rows))
        for i in maybe:
            if i not in texts:
                try:
                    texts[i] = flat(real(repo, path(i)).read_bytes().decode("utf-8", "ignore"))
                except OSError:
                    texts[i] = ""
            held[i] += (word in texts[i]) * (1 + 1 / ((len(words) + 1) * len(maybe)))    # a whole point a word; the rarer word breaks ties
    paths = [path(i) for i in sorted((i for i in held if held[i]), key=lambda i: (-held[i], i))[:top]]
    db.close()
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="do", required=True)
    sub.add_parser("build").add_argument("repo", nargs="?", default=".")
    sub.add_parser("update").add_argument("shards", nargs="+")
    finder = sub.add_parser("find")
    finder.add_argument("--repo", default=".")
    finder.add_argument("-n", type=int, default=10, help="paths printed at most")
    finder.add_argument("words", nargs="+")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # a path may be outside the console's code page
    if args.do == "build":
        start = time.perf_counter()
        count, out = build(Path(args.repo))
        print(f"{count} files indexed in {time.perf_counter() - start:.2f} s, {out.stat().st_size} bytes: {out}")
        return 0
    if args.do == "update":
        print(f"{update(Path('.'), args.shards)} files indexed")
        return 0
    if not any(trigrams(word) for word in args.words):
        raise SystemExit("trigram_index: a query needs three characters in a row with no space")
    paths = find(Path(args.repo), args.words, args.n)
    print("\n".join(paths), end="\n" if paths else "")
    return 0 if paths else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit as stop:
        if not isinstance(stop.code, str):
            raise
        print(stop.code, file=sys.stderr)
        sys.exit(2)                                              # an error is not "nothing found"
