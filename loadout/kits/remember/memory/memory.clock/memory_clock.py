"""A commit clock for a memory file: each fact says at which commit it became true, and git answers the rest.
Installed by memory.clock as .claude/hooks/memory_clock.py. Standard library only; needs git. Not a hook.

    python .claude/hooks/memory_clock.py check <file>          exit 1: a commit that does not exist, an id twice,
                                                               a fact line with no commit, a file not UTF-8
    python .claude/hooks/memory_clock.py asof <file> <commit>  the file as it stood at that commit (git show)
    python .claude/hooks/memory_clock.py --selftest

A fact line starts with its id in brackets (after indent or a list bullet, if any) and names the commit it was
set at by its hex id, never by a branch or tag name; a changed fact keeps what it was:

    [db] postgres 16 @4f2a91c; was sqlite @9be0d17 because writes blocked each other

Every other line is prose and is not read. One git process checks all commits of a file (cat-file --batch-check).
A commit exists while git still holds it: one amended or rebased away passes until git prunes it.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

FACT = re.compile(r"^\s*(?:[-*]\s+)?\[([^\]\s]+)\]\s")
COMMIT = re.compile(r"(?<![\w.])@([0-9a-f]{7,40})\b")               # not the @ inside a mail address
ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR")


def git(where: Path, *args: str, feed: str | None = None, raw: bool = False) -> subprocess.CompletedProcess:
    """git in that folder's own repo: inside a git hook the environment names another one. raw: bytes, not text."""
    env = {key: value for key, value in os.environ.items() if key not in ELSEWHERE}
    how = {} if raw else {"encoding": "utf-8", "errors": "replace"}
    try:
        return subprocess.run(["git", *args], cwd=where, input=feed, capture_output=True, env=env, **how)
    except FileNotFoundError:
        raise SystemExit("memory_clock: git is not on PATH")


def check(file: Path) -> list[str]:
    """What is wrong with the file's fact lines; empty when nothing is."""
    bad, seen, named = [], {}, []
    try:
        text = file.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        return [f"line 0: the file is not UTF-8 (byte {error.start}), so no fact in it was read"]
    for number, line in enumerate(text.splitlines(), 1):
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
        answers += [""] * (len(named) - len(answers))                     # not a repo: none exists
        bad += [f"line {number}: commit {commit} does not exist in this repo"      # a ref of that name is no commit id
                for (number, commit), answer in zip(named, answers)
                if " commit " not in answer or not answer.startswith(commit)]
    return sorted(bad, key=lambda item: int(item.split()[1].rstrip(":")))


def asof(file: Path, commit: str) -> subprocess.CompletedProcess:
    return git(file.parent, "show", f"{commit}:./{file.name}", raw=True)


def selftest() -> int:
    import tempfile
    signing = {"GIT_CONFIG_COUNT": "3", "GIT_CONFIG_KEY_0": "commit.gpgsign", "GIT_CONFIG_VALUE_0": "true",
               "GIT_CONFIG_KEY_1": "gpg.format", "GIT_CONFIG_VALUE_1": "ssh",
               "GIT_CONFIG_KEY_2": "gpg.ssh.program", "GIT_CONFIG_VALUE_2": "/no-signer-here"}
    bad, repo, old = [], Path(tempfile.mkdtemp()), {key: os.environ.get(key) for key in ("GIT_DIR", "PATH", *signing)}
    notes, heads, decoy = repo / "MEMORY.md", [], Path(tempfile.mkdtemp()) / "decoy"
    os.environ["GIT_DIR"] = str(decoy)                       # planted: a git hook's environment, naming another repo
    os.environ.update(signing)                               # planted: signing on and no signer, as at a cloud setup
    try:
        git(repo, "init", "-q", "--template=")               # 2026-12-04: no machine template (its hooks) in the fixture
        for text in (b"first \xe2\x86\x92 \xff\r\n", b"second\n", b"third\n"):
            notes.write_bytes(text)
            git(repo, "-c", "core.autocrlf=false", "add", "MEMORY.md")
            git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",   # a cloud setup signs commits and its signer is not running yet; nor the machine's hooks
                "-c", "core.hooksPath=" + os.devnull, "commit", "-q", "-m", "one more")
            heads.append(git(repo, "rev-parse", "HEAD").stdout.strip())
        if len(set(heads)) != 3 or not all(heads):
            print("MEMORY CLOCK FAILED (git made no commits here)")
            return 1
        bad += ["git ran in the repo the environment named, not in the file's own"] * decoy.exists()
        good = f"# notes\n[db] postgres @{heads[2][:7]}; was sqlite @{heads[0]} because locks\n[port] 8080 @{heads[1][:12]}\n"
        notes.write_text(good, encoding="utf-8")
        bad += ["a valid file failed: " + "; ".join(check(notes))] * bool(check(notes))
        notes.write_text(good + "[ci] green @" + "0" * 7 + "\n", encoding="utf-8")   # planted: no such commit
        bad += ["a commit that does not exist passed"] * (not any("does not exist" in item and "line 4" in item for item in check(notes)))
        notes.write_text(good + f"[db] mysql @{heads[1]}\n", encoding="utf-8")        # planted: the id twice
        bad += ["an id written twice passed"] * (not any("already on line 2" in item for item in check(notes)))
        notes.write_text(good + "[os] linux\n", encoding="utf-8")                     # planted: a fact with no clock
        bad += ["a fact with no commit passed"] * (not any("names no commit" in item for item in check(notes)))
        notes.write_text("\ufeff[ci] green @" + "0" * 7 + f"\n - [ci] red @{heads[0]}\n", encoding="utf-8")
        found = check(notes)                                 # planted: a byte order mark; an indented bullet
        bad += ["a fact after a byte order mark was not read"] * (not any("line 1: commit" in item for item in found))
        bad += ["a fact after a list bullet was not read"] * (not any("already on line 1" in item for item in found))
        git(repo, "branch", "abcdef1")                       # planted: a branch whose name looks like a commit id
        notes.write_text("[br] x @abcdef1\n[m] bob@abcdef1.invalid says so\n", encoding="utf-8")
        found = check(notes)
        bad += ["a branch name passed as a commit"] * (not any("line 1: commit" in item for item in found))
        bad += ["a mail address was read as a commit"] * (not any("line 2: [m] names no commit" in item for item in found))
        notes.write_bytes(b"[db] caf\xe9 @" + b"0" * 7 + b"\n")                       # planted: cp1252, not UTF-8
        bad += ["a file that is not UTF-8 was not named as one"] * (not any("not UTF-8" in item for item in check(notes)))
        bad += ["asof of a missing commit did not fail"] * (asof(notes, "0" * 7).returncode == 0)
        notes.unlink()                                       # planted: the file is gone from the folder since
        shown = subprocess.run([sys.executable, "-S", "-B", __file__, "asof", "MEMORY.md", heads[0]], cwd=repo,
                               capture_output=True)
        bad += ["asof of a file since deleted was not git show's bytes"] * (shown.stdout != b"first \xe2\x86\x92 \xff\r\n")
        os.environ["PATH"] = str(repo)                       # planted: no git to be found
        try:
            git(repo, "status")
            bad.append("git missing from PATH was not said")
        except SystemExit as said:
            bad += ["git missing from PATH was not said"] * ("PATH" not in str(said))
    finally:
        for key, value in old.items():
            os.environ.pop(key, None) if value is None else os.environ.update({key: value})
    for item in bad:
        print("  " + item)
    print("MEMORY CLOCK FAILED" if bad else "MEMORY CLOCK OK (3 commits: valid passes; missing commit, twice id, no "
          "commit, branch name, mail address, byte order mark, bullet, not UTF-8 caught; asof bytes; own repo only)")
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:2] == ["--selftest"]:
        return selftest()
    parser = argparse.ArgumentParser(description="A commit clock for a memory file.")
    parser.add_argument("action", choices=["check", "asof"])
    parser.add_argument("file", type=Path)
    parser.add_argument("commit", nargs="?")
    args = parser.parse_args()
    file = Path(os.path.abspath(args.file))                  # asof may name a file since deleted: not resolve()
    if not (file.is_file() if args.action == "check" else file.parent.is_dir()):
        parser.error(f"no such file: {args.file}")
    if args.action == "check":
        found = check(file)
        print("\n".join(found) if found else f"clock ok: {args.file}")
        return 1 if found else 0
    if not args.commit:
        parser.error("asof needs a commit")
    shown = asof(file, args.commit)
    sys.stdout.buffer.write(shown.stdout)                    # bytes: no newline or encoding is changed on the way
    sys.stderr.buffer.write(shown.stderr)
    return shown.returncode


if __name__ == "__main__":
    sys.exit(main())
