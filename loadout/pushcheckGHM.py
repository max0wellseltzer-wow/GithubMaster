"""Refuse a push that carries a retired email address. Run by .githooks/pre-push.

Why (2026-11-30): GithubMaster's history was rewritten to take an email address out of it. Commits made before the
rewrite still carry it, in old worktrees and old branches, and one push of them would publish it again. Until now a
session checked by hand before each push; this makes the check automatic and runs it on the commits being pushed only
(the ones the remote does not have yet), so it takes a moment, not a walk of the whole history.

The retired addresses are kept as SHA-256 hashes in RETIRED, never in plain text, so this file does not publish what it
guards. Every email-shaped string in each pushed commit's author, committer and message is hashed and compared.

    python loadout/pushcheckGHM.py <remote> <url> < (git's pre-push lines)   exit 1 when a pushed commit carries one
    python loadout/pushcheckGHM.py --hash <address>                          the hash to add to RETIRED
    python loadout/pushcheckGHM.py --range origin/master..HEAD                exit 1 when a merge in the range is lossy
    python loadout/pushcheckGHM.py --selftest

Also refuses a lossy merge (incident 2026-12-18: "Unable to write index" left a merge in progress, and the commit that
followed kept the branch's OLD copies of files master had changed, silently reverting merged PRs). For a merge M with
parents P1 (ours) and P2 (theirs): every file P2 changed since merge-base(P1, P2) that P1 did not change must be the
same in M as in P2. Each file that is not is named.
"""
import contextlib
import fnmatch
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RETIRED = {"18ca26f6798d3e937be83666ba42664d2bd6e64aa75bb93a7d0bff2306c80455"}   # rewritten out on 2026-11-30
REDO = "git reset --keep <ours> && git merge <theirs>"     # --keep: --hard is refused by the deny rules, and loses unsaved work
ZERO = re.compile(r"^0+$")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def digest(address: str) -> str:
    return hashlib.sha256(address.strip().lower().encode("utf-8")).hexdigest()


def git(repo, *args, env=None) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env).stdout


def carriers(repo, pushes: list[tuple[str, str]], retired=RETIRED) -> list[str]:
    """Short hashes of the pushed commits that carry a retired address. `pushes`: (local sha, remote sha) pairs."""
    bad = []
    for local, remote in pushes:
        if ZERO.match(local):                    # a branch deleted: nothing is sent
            continue
        known = not ZERO.match(remote) and git(repo, "cat-file", "-t", remote).strip() == "commit"
        span = [f"{remote}..{local}"] if known else [local, "--not", "--remotes"]
        for record in git(repo, "log", "--format=%x00%h%n%ae%n%ce%n%B", *span).split("\x00")[1:]:
            short, _, text = record.partition("\n")
            if any(digest(found) in retired for found in EMAIL.findall(text)):
                bad.append(short)
    return bad


def changed(repo, a, b) -> set[str]:
    return {f for f in git(repo, "diff", "--no-renames", "--name-only", "-z", a, b).split("\0") if f}


def lost_files(repo, merge) -> list[str] | None:
    """Files theirs changed and ours did not, that the merge commit does not carry as theirs has them. None when this
    copy holds only recent history (a shallow clone) and the two sides' common commit is not in it: nobody can tell."""
    parents = git(repo, "rev-list", "--parents", "-n", "1", merge).split()[1:]
    if len(parents) < 2:
        return []
    ours, theirs = parents[0], parents[1]
    base = git(repo, "merge-base", ours, theirs).strip()
    if not base:
        return None if git(repo, "rev-parse", "--is-shallow-repository").strip() == "true" else []
    only_theirs = changed(repo, base, theirs) - changed(repo, base, ours)
    return sorted(only_theirs & changed(repo, theirs, merge))


def lossy(repo, span: list[str]) -> list[str]:
    """'<short sha>: <file>' for every file lost by a merge commit in the rev-list span."""
    out = []
    for merge in git(repo, "rev-list", "--merges", *span).split():
        lost = lost_files(repo, merge)
        if lost is None:
            print(f"pushcheck: cannot tell whether merge {merge[:7]} lost files: this copy holds only recent history "
                  "(git fetch --unshallow, then push)", file=sys.stderr)
        out += [f"{merge[:7]}: {f}" for f in lost or []]
    return out


def push_spans(repo, pushes):
    for local, remote in pushes:
        if ZERO.match(local):
            continue
        known = not ZERO.match(remote) and git(repo, "cat-file", "-t", remote).strip() == "commit"
        # A merge a remote branch already holds is not this push's to redo: a branch that merges master would
        # else be refused for master's own old merges (2026-12-19: two of PR 420's stopped every such push).
        yield [local, "--not", *([remote] if known else []), "--remotes"]


def report_lossy(found) -> int:
    if not found:
        return 0
    print("push refused: lossy merge, these files lost the other side's changes (see loadout/pushcheckGHM.py):\n  "
          + "\n  ".join(found) + f"\nRedo the merge: {REDO}.", file=sys.stderr)
    return 1


def lossy_selftest() -> bool:
    """A merge that keeps ours' old copy of a file only theirs changed (and drops a file theirs added) is red;
    a real merge is green."""
    with tempfile.TemporaryDirectory(prefix="lossy-test-") as tmp:
        repo = Path(tmp)
        def run(*a):
            r = subprocess.run(["git", "-C", tmp, "-c", "user.email=t@t.t", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                            *a], capture_output=True, env=env, text=True)
            if r.returncode: raise RuntimeError(" ".join(a) + ": " + r.stderr)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}   # a hook's lent index is not ours
        def write(name, text):
            (repo / name).write_text(text)
        run("init", "-q", "-b", "main")
        write("a.py", "1\n"); write("b.py", "1\n"); run("add", "."); run("commit", "-q", "--no-verify", "-m", "base")
        run("checkout", "-q", "-b", "feat"); write("b.py", "2\n"); run("commit", "-qa", "--no-verify", "-m", "ours")
        run("checkout", "-q", "main"); write("a.py", "master\n"); write("new.md", "x\n"); run("add", ".")
        run("commit", "-q", "--no-verify", "-m", "theirs")
        run("checkout", "-q", "feat")
        run("merge", "-q", "--no-verify", "--no-edit", "main")
        good = git(repo, "rev-parse", "HEAD").strip()
        run("reset", "-q", "--hard", "HEAD~1")
        run("merge", "-q", "--no-commit", "-s", "ours", "main")          # tree stays ours: the incident's shape
        run("commit", "-q", "--no-verify", "--no-edit")
        bad = git(repo, "rev-parse", "HEAD").strip()
        spans = lambda local, remote: [x for span in push_spans(repo, [(local, remote)]) for x in lossy(repo, span)]  # noqa: E731
        mine = spans(bad, f"{bad}~1") == [f"{bad[:7]}: a.py", f"{bad[:7]}: new.md"]      # my own lossy merge: refused
        run("update-ref", "refs/remotes/origin/main", bad)                               # ...now published on a remote branch
        run("checkout", "-q", "-b", "other", f"{bad}~1"); write("c.py", "1\n"); run("add", "."); run("commit", "-q", "--no-verify", "-m", "c")
        other = git(repo, "rev-parse", "HEAD").strip()
        run("merge", "-q", "--no-verify", "--no-edit", bad)                              # a branch that merges it in
        tip = git(repo, "rev-parse", "HEAD").strip()
        theirs_old = spans(tip, other) == [] and spans(tip, "0" * 40) == []              # not this push's to redo
        # the advice works as it is written, and no rule of this repo refuses it
        run("checkout", "-q", "-B", "again", bad)
        for part in REDO.replace("<ours>", f"{bad}^1").replace("<theirs>", f"{bad}^2").split(" && "):
            run(*part.split()[1:], *["--no-edit", "--no-verify"] * (" merge " in part))
        rules = json.loads((HERE.parent / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"] if (
            HERE.parent / ".claude" / "settings.json").is_file() else []
        advice = lost_files(repo, "HEAD") == [] and not any(fnmatch.fnmatchcase(f"Bash({part})", rule.replace("[", "[[]"))
                                                            for part in REDO.split(" && ") for rule in rules)
        # a copy cut short before the two sides part: "cannot tell", said, not "nothing lost"
        run("branch", "lossy", bad)
        run("clone", "-q", "--depth", "2", "--branch", "lossy", repo.resolve().as_uri(), str(repo / "short"))
        with contextlib.redirect_stderr(io.StringIO()) as said:
            untold = lost_files(repo / "short", bad) is None and lossy(repo / "short", ["HEAD"]) == []
        untold = untold and f"cannot tell whether merge {bad[:7]}" in said.getvalue()
        return (lost_files(repo, good) == [] and lost_files(repo, bad) == ["a.py", "new.md"]
                and lossy(repo, [f"{bad}~1..{bad}"]) == [f"{bad[:7]}: a.py", f"{bad[:7]}: new.md"] and mine and theirs_old and untold and advice)


def selftest() -> bool:
    """A push of a commit authored with a retired address is refused, one that names it in its message too, a clean
    one passes, and a commit the remote already has is not looked at. Fails if the span or the hashing is wrong."""
    with tempfile.TemporaryDirectory(prefix="pushcheck-test-") as tmp:
        repo, retired = Path(tmp), {digest("old@example.com")}
        def commit(email, message):
            subprocess.run(["git", "-C", tmp, "-c", f"user.email={email}", "-c", "user.name=t", "-c", "commit.gpgsign=false", "commit", "-q",
                            "--allow-empty", "--no-verify", "-m", message], check=True)
            return git(repo, "rev-parse", "HEAD").strip()
        subprocess.run(["git", "init", "-q", tmp], check=True)
        old = commit("old@example.com", "made before the rewrite")
        base = commit("new@example.com", "clean")
        clean = commit("new@example.com", "clean too")
        named = commit("new@example.com", "mentions Old@Example.com in passing")
        zero = "0" * 40
        return (carriers(repo, [(clean, base)], retired) == []                     # only base..clean is sent
                and carriers(repo, [(old, zero)], retired) == [old[:7]]            # a new branch: all of it is new
                and carriers(repo, [(named, clean)], retired) == [named[:7]]       # in the message, any case
                and carriers(repo, [(zero, clean)], retired) == [])                # a delete sends nothing


def main() -> int:
    if "--selftest" in sys.argv:
        ok = selftest() and lossy_selftest()
        print("PUSHCHECK OK" if ok else "PUSHCHECK FAILED")
        return 0 if ok else 1
    if "--range" in sys.argv:
        return report_lossy(lossy(".", [sys.argv[sys.argv.index("--range") + 1]]))
    if "--hash" in sys.argv:
        print(digest(sys.argv[sys.argv.index("--hash") + 1]))
        return 0
    pushes = []
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if len(parts) == 4:
            pushes.append((parts[1], parts[3]))
    bad = carriers(".", pushes)
    if bad:
        print("push refused: " + ", ".join(bad) + " carr" + ("ies" if len(bad) == 1 else "y")
              + " an email address retired from this repo's history on 2026-11-30 (old, pre-rewrite commits). "
              "Push only branches made after the rewrite; never push the old history.", file=sys.stderr)
        return 1
    return report_lossy([x for span in push_spans(".", pushes) for x in lossy(".", span)])


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main())
