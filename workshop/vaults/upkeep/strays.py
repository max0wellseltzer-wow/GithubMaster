"""strays: work on a branch that the main branch never held, at any path, at any time in its history.

    python -B workshop/vaults/upkeep/strays.py                       every remote branch, most never-held files first
    python -B workshop/vaults/upkeep/strays.py --files <branch>      each never-held file of one branch
    python -B workshop/vaults/upkeep/strays.py --skip <file>         leave out the branches named in a file (open PR heads)
    python -B workshop/vaults/upkeep/strays.py --base origin/master --under origin/ --code
    python -B workshop/vaults/upkeep/strays.py --selftest

Why (2026-12-18): a hunt through 361 branches called 128 pieces "missing from master" that master had folded or
retired on purpose that same day. A file's absence from master's tree says nothing; master squash-merges, renames
and retires. The test that holds: was this exact content (the git blob) ever in master's history? A blob master
held once, under any name, is mined: merged, moved, folded or retired, and not to be brought back by a rescue.
What is left is content master never saw. A file that many branches carry is counted once, on the newest of them.
Each branch's count is split: NEW is a file at a path master never had (a piece or tool that never landed), and
EDIT is another version of a file master has or had (often an old copy; sometimes a fix that never merged).

Reads git only. Writes nothing. `--code` keeps scripts and notes (.py .md .txt .json .toml .sh .js) and drops logs
(usage.txt, exams.txt, *.jsonl, error-atlas). It does not judge worth: a never-held file may be a draft Max turned
down in words; check config/renames.txt, memory/ and workshop/vaults/sessions/UNDONE.md before a rescue.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CODE = (".py", ".md", ".txt", ".json", ".toml", ".sh", ".js")
LOGS = ("usage.txt", "exams.txt", "error-atlas.jsonl")


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(("git", "-C", str(repo)) + args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout


def held_ever(repo: Path, base: str) -> set:
    """Every blob the base branch has held in its whole history."""
    return {line.split(" ", 1)[0] for line in git(repo, "rev-list", "--objects", base).splitlines()}


def paths_ever(repo: Path, base: str) -> set:
    """Every path the base branch has had in its whole history."""
    return {line for line in git(repo, "log", base, "--name-only", "--format=").splitlines() if line}


def branch_blobs(repo: Path, ref: str) -> dict:
    blobs = {}
    for line in git(repo, "ls-tree", "-r", ref).splitlines():
        meta, path = line.split("\t", 1)
        if meta.split()[1] == "blob":
            blobs[path] = meta.split()[2]
    return blobs


def keeps(path: str, code: bool) -> bool:
    name = path.rsplit("/", 1)[-1]
    return not code or (name.endswith(CODE) and name not in LOGS and not name.endswith(".jsonl"))


def branches(repo: Path, base: str, under: str, skip: set) -> list:
    """[(date, branch)] of every branch there is to look at, newest first."""
    refs = []
    for line in git(repo, "for-each-ref", "--sort=-committerdate", "--format=%(committerdate:short) %(refname:short)",
                    "refs/remotes/" + under if under else "refs/heads").splitlines():
        date, ref = line.split(" ", 1)
        name = ref[len(under):] if under and ref.startswith(under) else ref
        if ref != base and not ref.endswith("/HEAD") and name not in skip:
            refs.append((date, ref))
    return refs


def strays(repo: Path, base: str, under: str, skip: set, code: bool) -> list:
    """[(date, branch, [paths])], newest branch first; a blob is given to the newest branch that carries it."""
    held, refs = held_ever(repo, base), branches(repo, base, under, skip)
    seen, rows = set(), []
    for date, ref in refs:
        mine = []
        for path, blob in branch_blobs(repo, ref).items():
            if blob not in held and blob not in seen and keeps(path, code):
                seen.add(blob)
                mine.append(path)
        if mine:
            rows.append((date, ref, sorted(mine)))
    return rows


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-24)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)

        def g(*args):
            subprocess.run(("git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false") + args,
                           capture_output=True, check=True)

        def put(name, text):
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_text(text, encoding="utf-8", newline="\n")
            g("add", name)

        g("init", "-q", "-b", "master")
        put("kept.py", "kept\n")
        put("retired.py", "retired on purpose\n")
        put("old/name.py", "moved later\n")
        g("commit", "-qm", "start")
        g("branch", "carries-retired")
        g("branch", "carries-old-name")
        g("rm", "-q", "retired.py")
        g("mv", "old/name.py", "new_name.py")
        g("commit", "-qm", "retire one, move one")
        g("switch", "-q", "-c", "fresh", "master")
        put("never.py", "master never saw this\n")
        put("usage.txt", "a bench row\n")
        g("commit", "-qm", "new work")
        g("switch", "-q", "-c", "twin", "master")
        put("copy/never.py", "master never saw this\n")
        g("commit", "-qm", "the same file on a second branch")
        g("switch", "-q", "master")
        rows = {ref: paths for _, ref, paths in strays(repo, "master", "", set(), False)}
        coded = {ref: paths for _, ref, paths in strays(repo, "master", "", set(), True)}
        skipped = strays(repo, "master", "", {"fresh", "twin"}, False)
        flat = [p for paths in rows.values() for p in paths]
        cases = [
            ("a file master retired is not a stray", "carries-retired" not in rows),
            ("a file master moved is not a stray", "carries-old-name" not in rows),
            ("content master never held is a stray", any(p.endswith("never.py") for p in flat)),
            ("one blob on two branches is counted once", sum(p.endswith("never.py") for p in flat) == 1),
            ("--code drops a bench log", "usage.txt" in flat and all("usage.txt" not in paths for paths in coded.values())),
            ("--skip leaves a branch out", skipped == []),
            ("the branches looked at are counted, with or without a stray", len(branches(repo, "master", "", set())) == 4),
        ]
    for what, ok in cases:
        print("ok  " if ok else "FAIL", what)
    bad = sum(not ok for _, ok in cases)
    print("STRAYS OK" if not bad else f"STRAYS FAILED: {bad}")
    return 1 if bad else 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()

    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("--base", default="origin/master")
    ask.add_argument("--under", default="origin/")
    ask.add_argument("--skip", default="")
    ask.add_argument("--files", default="")
    ask.add_argument("--code", action="store_true")
    said = ask.parse_args(argv)
    repo = Path(__file__).resolve().parents[3]
    base, under, only = said.base, said.under, said.files
    skip = {line.strip() for line in Path(said.skip).read_text(encoding="utf-8").splitlines() if line.strip()} if said.skip else set()
    rows = strays(repo, base, under, skip, said.code)
    known = paths_ever(repo, base)
    if only:
        for _, ref, paths in rows:
            if ref.endswith(only):
                print("\n".join(("EDIT  " if p in known else "NEW   ") + p for p in paths))
        return 0
    table = [(date, ref, [p for p in paths if p not in known], len(paths)) for date, ref, paths in rows]
    print("  NEW  EDIT  date        branch  (first new files)")
    for date, ref, new, total in sorted(table, key=lambda row: (-len(row[2]), -row[3])):
        print(f"{len(new):5d} {total - len(new):5d}  {date}  {ref}  "
              f"{', '.join(p.rsplit('/', 1)[-1] for p in new[:4])}{' ...' if len(new) > 4 else ''}")
    print(f"{sum(len(n) for _, _, n, _ in table)} new files and {sum(t - len(n) for _, _, n, t in table)} edits "
          f"master never held, on {len(rows)} branches (base {base}; looked at {len(branches(repo, base, under, skip))} branches)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:  # piped into head
        sys.exit(0)
