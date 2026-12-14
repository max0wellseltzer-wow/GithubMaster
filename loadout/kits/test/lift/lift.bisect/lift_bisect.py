"""lift.bisect: prints the first commit where one test failed, by testing commits in a temporary worktree.

    python lift_bisect.py <pytest-node-id>     e.g. python lift_bisect.py tests/test_a.py::test_one
    python lift_bisect.py --selftest

Card 290 (test/lift; bred from tests.lastfail x lift.changed, grafting: lastfail says what fails, changed says what
moved, the child names the first commit where that test failed). Builds the core only: the commit list is the first-parent
history of the node's own file (the card's lift.changed list is not read), at most 60 commits, and each step runs the
test once. The commits are tested in a detached `git worktree` under a temp folder, removed afterwards, so the working
tree and the branch are unchanged. Run on demand; never a hook. Cost every session: 0 at start; one test run per step,
about log2 of the range. Measured: not measured. The card's kill test (right on 10 seeded breaks, or git bisect run
no dearer) has not been run.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RUNNER = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
LIMIT = 60


def git_out(top: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=str(top), capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def first_bad(top: Path, node: str, runner: list = RUNNER) -> str:
    """The first commit (oldest-first search) at which the node fails; '' when it passes at HEAD or has no history."""
    path = node.split("::", 1)[0]
    commits = git_out(top, "log", "--first-parent", "--format=%H", f"-n{LIMIT}", "--", path).split()
    commits.reverse()
    if not commits:
        return ""
    work = Path(tempfile.mkdtemp(prefix="bisect-tree-")) / "tree"
    lo, hi, found = 0, len(commits) - 1, ""

    def fails(sha: str) -> bool:
        git_out(top, "worktree", "add", "--detach", "-f", str(work), sha)
        try:
            return subprocess.run(runner + [node], cwd=str(work), capture_output=True, timeout=600).returncode != 0
        finally:
            git_out(top, "worktree", "remove", "--force", str(work))

    if not fails(commits[hi]):
        shutil.rmtree(work.parent, ignore_errors=True)
        return ""
    while lo <= hi:
        mid = (lo + hi) // 2
        if fails(commits[mid]):
            found, hi = commits[mid], mid - 1
        else:
            lo = mid + 1
    shutil.rmtree(work.parent, ignore_errors=True)
    return found


def selftest() -> int:
    top = Path(tempfile.mkdtemp(prefix="bisect-test-"))
    git_out(top, "init", "-q")
    git_out(top, "config", "user.email", "t@t")
    git_out(top, "config", "user.name", "t")
    git_out(top, "config", "commit.gpgsign", "false")
    shas = []
    for n in range(5):
        (top / "state.txt").write_text("BROKEN" if n >= 3 else "fine", encoding="utf-8")
        git_out(top, "add", "state.txt")
        git_out(top, "commit", "-q", "-m", f"step {n}")
        shas.append(git_out(top, "rev-parse", "HEAD"))
    fake = [sys.executable, "-S", "-c", "import pathlib,sys; sys.exit(1 if 'BROKEN' in pathlib.Path('state.txt').read_text() else 0)"]
    before = git_out(top, "status", "--porcelain")
    bad = []
    bad += ["first bad commit not named"] * (first_bad(top, "state.txt::x", fake) != shas[3])
    bad += ["worktree left behind"] * ("bisect-tree" in git_out(top, "worktree", "list"))
    bad += ["working tree changed"] * (git_out(top, "status", "--porcelain") != before)
    (top / "state.txt").write_text("fine", encoding="utf-8")
    git_out(top, "commit", "-q", "-am", "healed")
    bad += ["spoke on a green head"] * (first_bad(top, "state.txt::x", fake) != "")
    shutil.rmtree(top, ignore_errors=True)
    print("LIFT.BISECT " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        print(__doc__.split("\n\n")[1].strip())
        sys.exit(2)
    sha = first_bad(Path.cwd(), sys.argv[1])
    print(sha or "no failing commit (passes at HEAD, or no history for this file)")
    sys.exit(0 if sha else 1)
