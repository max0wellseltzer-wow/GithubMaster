"""merge-queue: resolve an append-only log's merge conflict by keeping both sides' rows.

Run it inside a merge that stopped on a conflict (`git merge origin/master` on the PR's branch). For each file:
master's file as it is, then the branch's added rows that master does not already hold and did not remove.
It refuses a file the branch removed rows from (a log that is not append-only must be resolved by hand).

    python union_logs.py <branch ref> <file> [<file> ...]      e.g. HEAD workshop/bench/exams.txt
    python union_logs.py --selftest
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path


def git(*args: str, cwd: str | None = None) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True, cwd=cwd,
                          encoding="utf-8").stdout


def changed(base: str, side: str, path: str, sign: str, cwd: str | None) -> list[str]:
    diff = git("diff", "--no-ext-diff", "--no-color", base, side, "--", path, cwd=cwd).splitlines()
    rows = diff[next((n for n, line in enumerate(diff) if line.startswith("@@")), len(diff)):]   # after the ---/+++ header
    return [line[1:] for line in rows if line.startswith(sign)]


def union(ref: str, path: str, base_branch: str = "origin/master", cwd: str | None = None) -> int:
    base = git("merge-base", base_branch, ref, cwd=cwd).strip()
    if changed(base, ref, path, "-", cwd):
        raise SystemExit(f"REFUSED: the branch removed rows from {path}; resolve it by hand")
    master = git("show", f"{base_branch}:{path}", cwd=cwd).splitlines()
    have = set(master) | set(changed(base, base_branch, path, "-", cwd))
    new = [row for row in changed(base, ref, path, "+", cwd) if row not in have]
    Path(cwd or ".", path).write_text("\n".join(master + new) + "\n", encoding="utf-8", newline="\n")
    git("add", "--", path, cwd=cwd)
    print(f"{path}: master's {len(master)} rows + {len(new)} from the branch")
    return len(new)


def selftest() -> int:
    d = tempfile.mkdtemp()
    run = lambda *a: git(*a, cwd=d)  # noqa: E731
    run("init", "-q", "--template=", "-b", "master"); run("config", "user.email", "t@example.invalid"); run("config", "user.name", "t")
    # 2026-12-04: shut out the machine's signer, hooks, line-ending and merge prefs in this throwaway repo
    for k, v in (("commit.gpgsign", "false"), ("core.hooksPath", os.devnull), ("core.autocrlf", "false"),
                 ("core.safecrlf", "false"), ("merge.ff", "true"), ("core.editor", "true")):
        run("config", k, v)
    log = Path(d, "log.txt")
    log.write_text("a\nb\n"); run("add", "."); run("commit", "-qm", "base")
    run("checkout", "-qb", "pr"); log.write_text("a\nb\n++pr1\nshared\n"); run("commit", "-qam", "pr")
    run("checkout", "-q", "master"); log.write_text("b\nm1\nshared\n"); run("commit", "-qam", "m")
    run("checkout", "-q", "pr")
    subprocess.run(["git", "merge", "-q", "master"], cwd=d, capture_output=True)
    added = union("HEAD", "log.txt", "master", cwd=d)
    got = log.read_text().splitlines()
    bad = [] if (got, added) == (["b", "m1", "shared", "++pr1"], 1) else [f"got {got}, added {added}"]
    print("\n".join("  " + b for b in bad) + ("UNION_LOGS FAILED" if bad else "UNION_LOGS OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    for f in sys.argv[2:]:
        union(sys.argv[1], f)
