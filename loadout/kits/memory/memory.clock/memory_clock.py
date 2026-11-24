"""A commit clock for a memory file: each fact says at which commit it became true, and git answers the rest.
Installed by memory.clock as .claude/hooks/memory_clock.py. Standard library only; needs git. Not a hook.

    python .claude/hooks/memory_clock.py check <file>          exit 1: a commit that does not exist, an id twice,
                                                               a fact line with no commit
    python .claude/hooks/memory_clock.py asof <file> <commit>  the file as it stood at that commit (git show)
    python .claude/hooks/memory_clock.py --selftest

A fact line starts with its id in brackets and names the commit it was set at; a changed fact keeps what it was:

    [db] postgres 16 @4f2a91c; was sqlite @9be0d17 because writes blocked each other

Every other line is prose and is not read. One git process checks all commits of a file (cat-file --batch-check).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

FACT = re.compile(r"^\[([^\]\s]+)\]\s")
COMMIT = re.compile(r"@([0-9a-f]{7,40})\b")


def git(where: Path, *args: str, feed: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=where, input=feed, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


def check(file: Path) -> list[str]:
    """What is wrong with the file's fact lines; empty when nothing is."""
    bad, seen, named = [], {}, []
    for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
        fact = FACT.match(line)
        if not fact:
            continue
        if fact[1] in seen:
            bad.append(f"line {number}: id [{fact[1]}] is already on line {seen[fact[1]]}")
        seen.setdefault(fact[1], number)
        commits = COMMIT.findall(line)
        if not commits:
            bad.append(f"line {number}: [{fact[1]}] names no commit (@ and 7 to 40 hex digits)")
        named += [(number, commit) for commit in commits]
    if named:
        feed = "".join(commit + "^{commit}\n" for _, commit in named)
        answers = git(file.parent, "cat-file", "--batch-check", feed=feed).stdout.splitlines()
        answers += [""] * (len(named) - len(answers))                     # no git, or not a repo: none exists
        bad += [f"line {number}: commit {commit} does not exist in this repo"
                for (number, commit), answer in zip(named, answers) if " commit " not in answer]
    return sorted(bad, key=lambda item: int(item.split()[1].rstrip(":")))


def asof(file: Path, commit: str) -> subprocess.CompletedProcess:
    return git(file.parent, "show", f"{commit}:./{file.name}")


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    notes, heads = repo / "MEMORY.md", []
    git(repo, "init", "-q")
    for text in ("first\n", "second\n", "third\n"):
        notes.write_text(text, encoding="utf-8")
        git(repo, "add", "MEMORY.md")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", text.strip())
        heads.append(git(repo, "rev-parse", "HEAD").stdout.strip())
    if len(set(heads)) != 3 or not all(heads):
        print("MEMORY CLOCK FAILED (git made no commits here)")
        return 1
    good = f"# notes\n[db] postgres @{heads[2][:7]}; was sqlite @{heads[0]} because locks\n[port] 8080 @{heads[1][:12]}\n"
    notes.write_text(good, encoding="utf-8")
    bad += ["a valid file failed: " + "; ".join(check(notes))] * bool(check(notes))
    notes.write_text(good + "[ci] green @" + "0" * 7 + "\n", encoding="utf-8")       # planted: no such commit
    bad += ["a commit that does not exist passed"] * (not any("does not exist" in item and "line 4" in item for item in check(notes)))
    notes.write_text(good + f"[db] mysql @{heads[1]}\n", encoding="utf-8")            # planted: the id twice
    bad += ["an id written twice passed"] * (not any("already on line 2" in item for item in check(notes)))
    notes.write_text(good + "[os] linux\n", encoding="utf-8")                         # planted: a fact with no clock
    bad += ["a fact with no commit passed"] * (not any("names no commit" in item for item in check(notes)))
    bad += ["asof did not return the older text"] * (asof(notes, heads[0]).stdout != "first\n")
    bad += ["asof of a missing commit did not fail"] * (asof(notes, "0" * 7).returncode == 0)
    for item in bad:
        print("  " + item)
    print("MEMORY CLOCK FAILED" if bad else "MEMORY CLOCK OK (3 commits: valid passes; missing commit, twice id, no commit caught; asof older text)")
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:2] == ["--selftest"]:
        return selftest()
    parser = argparse.ArgumentParser(description="A commit clock for a memory file.")
    parser.add_argument("action", choices=["check", "asof"])
    parser.add_argument("file", type=Path)
    parser.add_argument("commit", nargs="?")
    args = parser.parse_args()
    if not args.file.is_file():
        parser.error(f"no such file: {args.file}")
    file = args.file.resolve()
    if args.action == "check":
        found = check(file)
        print("\n".join(found) if found else f"clock ok: {args.file}")
        return 1 if found else 0
    if not args.commit:
        parser.error("asof needs a commit")
    shown = asof(file, args.commit)
    sys.stdout.write(shown.stdout)
    sys.stderr.write(shown.stderr)
    return shown.returncode


if __name__ == "__main__":
    sys.exit(main())
