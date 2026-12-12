"""Refuse a push that carries a retired email address. Run by .githooks/pre-push.

Why (2026-11-30): GithubMaster's history was rewritten to take an email address out of it. Commits made before the
rewrite still carry it, in old worktrees and old branches, and one push of them would publish it again. Until now a
session checked by hand before each push; this makes the check automatic and runs it on the commits being pushed only
(the ones the remote does not have yet), so it takes a moment, not a walk of the whole history.

The retired addresses are kept as SHA-256 hashes in RETIRED, never in plain text, so this file does not publish what it
guards. Every email-shaped string in each pushed commit's author, committer and message is hashed and compared.

    python loadout/pushcheckGHM.py <remote> <url> < (git's pre-push lines)   exit 1 when a pushed commit carries one
    python loadout/pushcheckGHM.py --hash <address>                          the hash to add to RETIRED
    python loadout/pushcheckGHM.py --selftest
"""
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RETIRED = {"18ca26f6798d3e937be83666ba42664d2bd6e64aa75bb93a7d0bff2306c80455"}   # rewritten out on 2026-11-30
ZERO = re.compile(r"^0+$")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def digest(address: str) -> str:
    return hashlib.sha256(address.strip().lower().encode("utf-8")).hexdigest()


def git(repo, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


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
        ok = selftest()
        print("PUSHCHECK OK" if ok else "PUSHCHECK FAILED")
        return 0 if ok else 1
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
