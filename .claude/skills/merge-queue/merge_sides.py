"""merge-sides: prove a merge took each side's file where only that side changed it. Changes nothing.

Every file only one side changed since the base must equal that side in the result; a file both sides changed is
listed for a person to read, and fails if it still holds a conflict marker. Run it before `git commit` of a merge
(the result is then the index), or after it (`--result <commit>`).

Why: git's merge base is wrong after earlier merges of the same branches (2026-12-04, five master merges into one
integration branch), and a hand resolve can take the wrong side of a file git never flagged. Name the real base
with --base: the commit of theirs that ours last took.

Usage:
  python merge_sides.py [--base REF] [--ours HEAD] [--theirs MERGE_HEAD] [--result REF]
  python merge_sides.py --selftest
Exit 0 when every one-side file equals its side and no both-sides file holds a marker; else 1.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

MARKERS = ("<<<<<<< ", ">>>>>>> ")


def git(*args: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "--literal-pathspecs", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=check)


def changed(a: str, b: str, cwd: Path | None = None) -> set[str]:
    out = git("diff", "-z", "--name-only", "--no-renames", a, b, cwd=cwd).stdout
    return {f for f in out.split("\0") if f}


def equal(side: str, path: str, result: str | None, cwd: Path | None = None) -> bool:
    """result None = the index (a merge not yet committed)."""
    words = ["diff", "--quiet"] + (["--cached", side] if result is None else [side, result]) + ["--", path]
    return git(*words, cwd=cwd, check=False).returncode == 0


def marked(path: str, result: str | None, cwd: Path | None = None) -> bool:
    shown = git("show", (":" if result is None else result + ":") + path, cwd=cwd, check=False)
    return shown.returncode == 0 and any(line.startswith(MARKERS) for line in shown.stdout.splitlines())


def check(base: str, ours: str, theirs: str, result: str | None, cwd: Path | None = None) -> tuple[list, list, dict]:
    o, t = changed(base, ours, cwd), changed(base, theirs, cwd)
    wrong = [(f, side) for side, files in ((ours, o - t), (theirs, t - o)) for f in sorted(files)
             if not equal(side, f, result, cwd)]
    both = sorted(o & t)
    return wrong, [f for f in both if marked(f, result, cwd)], {"ours": len(o - t), "theirs": len(t - o), "both": both}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", help="the real base: the commit of theirs that ours last took (default: git's merge-base)")
    ap.add_argument("--ours", help="default HEAD, or the result's first parent with --result")
    ap.add_argument("--theirs", help="default MERGE_HEAD, or the result's second parent with --result")
    ap.add_argument("--result", help="a commit; default the index (a merge in progress)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    a.ours = a.ours or (a.result + "^1" if a.result else "HEAD")
    a.theirs = a.theirs or (a.result + "^2" if a.result else "MERGE_HEAD")
    base = a.base or git("merge-base", a.ours, a.theirs).stdout.strip()
    if not a.base:
        print(f"base: git's merge-base {base[:8]}; name the real one with --base if {a.ours} took {a.theirs} before")
    wrong, marks, n = check(base, a.ours, a.theirs, a.result)
    print(f"one side only: {n['ours']} ours, {n['theirs']} theirs; both sides: {len(n['both'])}")
    for f in n["both"]:
        print("  read: " + f)
    for f, side in wrong:
        print(f"WRONG SIDE: {f} differs from {side}, the only side that changed it")
    for f in marks:
        print(f"MARKER: {f} still holds a conflict marker")
    print("MERGE SIDES " + ("FAILED" if wrong or marks else "OK"))
    return 1 if wrong or marks else 0


def selftest() -> int:
    import os
    problems = []
    # the machine's own git config (signing, merge.ff=only, hooksPath, autocrlf) must not reach the temp repo
    kept = {k: os.environ.get(k) for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")}
    os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    try:
        return _selftest(problems)
    finally:
        for k, v in kept.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _selftest(problems: list) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        r = Path(tmp)

        def run(*args, check=True):
            return git(*args, cwd=r, check=check)

        def put(name, text):
            (r / name).write_text(text, encoding="utf-8")

        run("init", "-q", "-b", "main")
        run("config", "user.email", "t@t")
        run("config", "user.name", "t")
        run("config", "commit.gpgsign", "false")
        for name in ("a.txt", "b.txt", "c.txt", "d e.txt", "g[1].txt"):
            put(name, name + " base\n")
        run("add", "-A")
        run("commit", "-qm", "base", "--no-verify")
        run("checkout", "-qb", "side")
        put("b.txt", "b theirs\n")
        put("c.txt", "c theirs\n")
        put("d e.txt", "d theirs\n")
        put("g[1].txt", "g theirs\n")
        run("commit", "-qam", "theirs", "--no-verify")
        run("checkout", "-q", "main")
        put("a.txt", "a ours\n")
        put("c.txt", "c ours\n")
        run("commit", "-qam", "ours", "--no-verify")
        run("merge", "-q", "--no-commit", "side", check=False)
        base = run("merge-base", "HEAD", "side").stdout.strip()
        put("c.txt", "c ours\nc theirs\n")
        run("add", "c.txt")
        wrong, marks, n = check(base, "HEAD", "side", None, r)
        if wrong or marks or n["both"] != ["c.txt"]:
            problems.append(f"a clean merge was faulted: {wrong} {marks} {n}")
        put("d e.txt", "d e.txt base\n")                     # theirs' file put back to the base by hand
        put("g[1].txt", "g[1].txt base\n")                   # a name git would read as a glob
        put("c.txt", "<<<<<<< HEAD\nc ours\n=======\nc theirs\n>>>>>>> side\n")
        run("add", "-A")
        wrong, marks, n = check(base, "HEAD", "side", None, r)
        if wrong != [("d e.txt", "side"), ("g[1].txt", "side")]:
            problems.append(f"a one-side file put back to the base was not caught: {wrong}")
        if marks != ["c.txt"]:
            problems.append(f"a conflict marker left in a both-sides file was not caught: {marks}")
        put("d e.txt", "d theirs\n")
        put("g[1].txt", "g theirs\n")
        put("c.txt", "c both\n")
        run("add", "-A")
        run("commit", "-qm", "merge", "--no-verify")
        wrong, marks, _ = check(base, "HEAD^1", "HEAD^2", "HEAD", r)
        if wrong or marks:
            problems.append(f"a committed merge (--result) was faulted: {wrong} {marks}")
        here = Path.cwd()
        try:
            import os
            os.chdir(r)
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                code = main(["--result", "HEAD", "--base", base])
            if code != 0:
                problems.append("--result alone (no MERGE_HEAD) did not read the merge's parents")
        finally:
            os.chdir(here)
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("MERGE SIDES SELFTEST " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
