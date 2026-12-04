"""merge-queue: resolve an append-only log's merge conflict by keeping both sides' rows.

Run it inside a merge that stopped on a conflict (`git merge origin/master` on the PR's branch). For each file:
master's file as it is, then the branch's added rows that master does not already hold and did not remove.
It refuses a file the branch removed rows from (a log that is not append-only must be resolved by hand).
Rows are counted, not diffed: a row the branch moved is not a removal, and a row logged twice is added twice
(2026-12-04: git's line diff called moved rows removed, and refused workshop/bench/usage.txt with no row gone).

    python union_logs.py <branch ref> <file> [<file> ...]      e.g. HEAD workshop/bench/exams.txt
    python union_logs.py --selftest
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path


def git(*args: str, cwd: str | None = None) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True, cwd=cwd,
                          encoding="utf-8").stdout


def rows(ref: str, path: str, cwd: str | None) -> list[str]:
    try:
        return git("show", f"{ref}:{path}", cwd=cwd).splitlines()
    except subprocess.CalledProcessError:
        return []                                       # the file is new on this side


def union(ref: str, path: str, base_branch: str = "origin/master", cwd: str | None = None) -> int:
    base = git("merge-base", base_branch, ref, cwd=cwd).strip()
    was, ours, master = (rows(r, path, cwd) for r in (base, ref, base_branch))
    if Counter(was) - Counter(ours):
        raise SystemExit(f"REFUSED: the branch removed rows from {path}; resolve it by hand")
    owed = Counter(ours) - Counter(was) - (Counter(master) - Counter(was))   # the branch's rows master lacks
    new = []
    for row in ours:
        if owed[row] > 0:
            new.append(row)
            owed[row] -= 1
    Path(cwd or ".", path).write_text("\n".join(master + new) + "\n", encoding="utf-8", newline="\n")
    git("add", path, cwd=cwd)
    print(f"{path}: master's {len(master)} rows + {len(new)} from the branch")
    return len(new)


def scenario(base: str, pr: str, master: str) -> tuple[list[str], int] | str:
    """A log at `base`, then `pr` on a branch and `master` on master, merged into the branch and unioned."""
    d = tempfile.mkdtemp()
    run = lambda *a: git(*a, cwd=d)  # noqa: E731
    run("init", "-q", "-b", "master"); run("config", "user.email", "t@example.invalid"); run("config", "user.name", "t")
    log = Path(d, "log.txt")
    log.write_text(base); run("add", "."); run("commit", "-qm", "base")
    run("checkout", "-qb", "pr"); log.write_text(pr); run("commit", "-qam", "pr")
    run("checkout", "-q", "master"); log.write_text(master); run("commit", "-qam", "m")
    run("checkout", "-q", "pr")
    subprocess.run(["git", "merge", "-q", "master"], cwd=d, capture_output=True)
    try:
        added = union("HEAD", "log.txt", "master", cwd=d)
    except SystemExit as why:
        return str(why)
    return log.read_text().splitlines(), added


def selftest() -> int:
    cases = [  # (what, base, branch, master, expected)
        ("both added", "a\nb\n", "a\nb\npr1\nshared\n", "b\nm1\nshared\n", (["b", "m1", "shared", "pr1"], 1)),
        ("a moved row is no removal; a row logged twice comes twice", "a\nb\n", "b\na\nx\nx\n", "a\nb\nm2\n",
         (["a", "b", "m2", "x", "x"], 2)),
        ("a removed row is refused", "a\nb\n", "a\nx\n", "a\nb\nm\n", "REFUSED"),
    ]
    bad = []
    for what, base, pr, master, want in cases:
        got = scenario(base, pr, master)
        ok = got.startswith(want) if isinstance(want, str) and isinstance(got, str) else got == want
        bad += [] if ok else [f"{what}: got {got}"]
    print("\n".join("  " + b for b in bad) + ("\nUNION_LOGS FAILED" if bad else "UNION_LOGS OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    for f in sys.argv[2:]:
        union(sys.argv[1], f)
