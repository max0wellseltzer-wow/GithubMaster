"""Which files changed since a named job last digested them: content hashes kept in one file. Standard library only.

    python .claude/hooks/digests.py changed <job> [--repo R]           new, changed and gone files, one a line; exit 1 if none
    python .claude/hooks/digests.py mark <job> [<file> ...] [--repo R]  the files as the job has now digested them (all if none named)

The files are the ones git lists, tracked and untracked, less what .gitignore leaves out. Each job (a name: an
index build, a summary, a night run) keeps its own record in .claude/digests.json: per file its size, its time of
change and a BLAKE2b hash of its bytes. As restic does, a file whose size and time are both as recorded is taken as
unchanged without being read; any other is hashed, and only a different hash makes it changed (a file touched or
rewritten with the same bytes is not). A symlink is taken as git takes it: its own target text is hashed, never
the file it points to, and a dangling link is still listed. The repository is git's top folder (`--repo` or the
current folder may be any folder inside it), so the record is always <top>/.claude/digests.json, and named files are
read against that top folder, never the current folder; a named file git does not list is refused (exit 2).
Not seen, stated: an edit that keeps the size and lands within the same
nanosecond time stamp. Exit 2 on an error (not a git repository).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

KEPT = ".claude/digests.json"


def top(folder: Path) -> Path:
    """git's top folder for any folder inside a work tree; exit 2 when it is not in one."""
    try:
        done = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    except OSError as err:
        print(f"digests: git could not run: {err}", file=sys.stderr)
        raise SystemExit(2)
    if done.returncode or not done.stdout.strip():
        print(f"digests: {folder} is not in a git repository", file=sys.stderr)
        raise SystemExit(2)
    return Path(done.stdout.strip())


def present(path: Path) -> bool:
    """A file or a symlink (dangling or not, never followed), as git lists them."""
    return path.is_symlink() or path.is_file()


def listed(repo: Path) -> list:
    done = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True)
    if done.returncode:
        print(f"digests: {repo} is not a git repository", file=sys.stderr)
        raise SystemExit(2)
    names = {p for p in done.stdout.decode("utf-8", "replace").split("\0") if p and p != KEPT}
    return sorted(p for p in names if present(repo / p))


def state(repo: Path, rel: str, before: list | None = None) -> list:
    """[size, time of change, hash]; the hash is read only when size or time differ from `before`."""
    path = repo / rel
    info = path.lstat()
    if before and before[:2] == [info.st_size, info.st_mtime_ns]:
        return before
    body = b"link:" + os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()
    return [info.st_size, info.st_mtime_ns, hashlib.blake2b(body, digest_size=16).hexdigest()]


def load(repo: Path) -> dict:
    try:
        every = json.loads((repo / KEPT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {job: kept for job, kept in every.items() if isinstance(kept, dict)} if isinstance(every, dict) else {}


def changed(repo: Path, job: str) -> list:
    """(what, path) for each file new, changed or gone since `mark <job>`, by path."""
    kept, out = load(repo).get(job, {}), []
    now = listed(repo)
    for rel in now:
        if rel not in kept:
            out.append(("new", rel))
        elif state(repo, rel, kept[rel])[2] != kept[rel][2]:
            out.append(("changed", rel))
    return sorted(out + [("gone", rel) for rel in set(kept) - set(now)], key=lambda item: item[1])


def mark(repo: Path, job: str, names: list | None = None) -> int:
    """Record the files (every listed one when none are named) as the job's; returns how many were recorded."""
    every = load(repo)
    kept = every.setdefault(job, {})
    now = listed(repo)
    if names:
        # the folders resolved, not the file (a link git lists stays itself): on macOS /var is /private/var, and on
        # Windows RUNNER~1 is a short name, so a name and its repo given two ways still meet
        top = Path(repo).resolve()
        wanted = {Path(os.path.relpath(Path(os.path.abspath(repo / name)).parent.resolve() / Path(name).name, top)).as_posix()
                  for name in names}
        unknown = sorted(rel for rel in wanted - set(now) if rel not in kept)
        if unknown:
            print(f"digests: not a file git lists in {repo} (names are read from its top folder): {', '.join(unknown)}", file=sys.stderr)
            raise SystemExit(2)
        for rel in wanted - set(now):
            kept.pop(rel, None)
        now = sorted(wanted & set(now))
    else:
        every[job] = kept = {rel: kept[rel] for rel in now if rel in kept}
    for rel in now:
        kept[rel] = state(repo, rel, kept.get(rel))
    (repo / KEPT).parent.mkdir(parents=True, exist_ok=True)
    (repo / KEPT).write_text(json.dumps(every, separators=(",", ":")), encoding="utf-8")
    return len(now)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verb", choices=["changed", "mark"])
    ap.add_argument("job")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--repo", type=Path, default=Path("."))
    a = ap.parse_args()
    root = top(a.repo)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        if a.verb == "mark":
            print(f"{mark(root, a.job, a.files)} files recorded as digested by {a.job}")
            sys.exit(0)
        found = changed(root, a.job)
    except OSError as err:
        print(f"digests: {err}", file=sys.stderr)
        sys.exit(2)
    print("\n".join(f"{what} {rel}" for what, rel in found), end="\n" if found else "")
    sys.exit(0 if found else 1)
