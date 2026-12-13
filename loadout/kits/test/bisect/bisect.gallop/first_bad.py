"""The commit that broke a command, found by code in one call: gallop back to a commit where it passes, then halve.

    python .claude/skills/first-bad/first_bad.py "<command>" [--timeout SECONDS] [--repo <repo>]
    python first_bad.py --selftest

Binary search, with the galloping start of exponential search (Bentley and Yao, 1976) because nobody knows a good
commit beforehand: the command is run at HEAD, then 1, 2, 4, 8 ... commits back until it passes, then the gap between
that commit and the last failing one is halved until two neighbours are left. A break 100 commits back costs about
15 runs, and the session spends one call and reads five lines, where finding it by reading diffs costs a turn per guess.
`git bisect` does the halving but wants a good commit named first, and it checks commits out in the folder being
worked in; this never touches that folder. Every run happens in a throwaway git worktree in the system temp folder,
removed at the end, and only the command's exit status and its last lines at the first bad commit are kept. What a
run leaves behind (compiled files, caches) is deleted before the next commit is tried: on 2026-11-24, in a live
session, a .pyc compiled at one commit was loaded at the next, whose source had the same size and second, and every
commit failed.

It answers one of four things: the first bad commit (with the last good one, the files it changed and the failure's
last lines); "passes at HEAD", when the failure is in uncommitted work; "fails in every commit"; or why it could not
run. History is followed along first parents, so a merge is one step. What it assumes, as every bisection does: once
broken, the command stays broken up to HEAD. A command that passes or fails at random gives a wrong commit. A
worktree holds only what git tracks: a command that needs an ignored file (a virtual environment, .env, built
output) fails in every commit, and that is said. Standard library only.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

REACH = 4096          # commits back it will look


def search(count: int, passes) -> tuple[int, int, int]:
    """Over commits 0 (HEAD) to count-1 (oldest), with passes(i) run as few times as it takes:
    (first bad, last good, runs). first bad is -1 when HEAD passes; last good is -1 when nothing passes."""
    runs, known = 0, {}
    def ask(i: int) -> bool:
        nonlocal runs
        if i not in known:
            runs += 1
            known[i] = bool(passes(i))
        return known[i]
    if ask(0):
        return -1, 0, runs
    bad, good, step = 0, -1, 1
    while good < 0 and bad < count - 1:                      # gallop: 1, 2, 4, 8 ... back, and the oldest commit last
        at = min(step, count - 1)
        if ask(at):
            good = at
        else:
            bad, step = at, step * 2
    while good - bad > 1:                                    # halve
        middle = (bad + good) // 2
        if ask(middle):
            good = middle
        else:
            bad = middle
    return bad, good, runs


def git(repo: Path, *args: str) -> str:
    """git's answer, or "" when it failed or is not installed."""
    try:
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def find(repo: Path, command: str, timeout: int = 600) -> list[str]:
    """The lines to print. The first begins with FIRST BAD, PASSES AT HEAD, FAILS IN EVERY COMMIT or COULD NOT RUN."""
    commits = git(repo, "rev-list", "--first-parent", f"--max-count={REACH}", "HEAD").split()
    if not commits:
        return ["COULD NOT RUN: this folder is not a git repo with a commit."]
    inside = git(repo, "rev-parse", "--show-prefix")         # the command runs in the same subfolder of the worktree
    tree, tails = Path(tempfile.mkdtemp(prefix="first-bad-")) / "tree", {}
    if git(repo, "worktree", "add", "--detach", str(tree), commits[0]) == "" and not tree.is_dir():
        return ["COULD NOT RUN: git could not make a worktree in " + str(tree.parent)]
    def passes(i: int) -> bool:
        subprocess.run(["git", "checkout", "--detach", "-q", "-f", commits[i]], cwd=tree, capture_output=True)
        subprocess.run(["git", "clean", "-fdxq"], cwd=tree, capture_output=True)      # what the last run built is stale here
        try:
            done = subprocess.run(command, shell=True, cwd=tree / inside, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=timeout)
            said, ok = (done.stdout + "\n" + done.stderr).strip().splitlines(), done.returncode == 0
        except subprocess.TimeoutExpired:
            said, ok = [f"no answer in {timeout} seconds"], False
        tails[i] = [line[:200] for line in said[-5:]]
        return ok
    try:
        bad, good, runs = search(len(commits), passes)
    finally:
        git(repo, "worktree", "remove", "--force", str(tree))
        git(repo, "worktree", "prune")
        if tree.parent.is_dir() and not any(tree.parent.iterdir()):
            tree.parent.rmdir()
    note = f"{runs} runs over {len(commits)} commits, in a throwaway worktree; this folder was not touched."
    if bad < 0:
        return ["PASSES AT HEAD: the command passes on what is committed. The failure is in uncommitted work "
                "(`git status`, `git diff`), or needs a file git does not track.", note]
    if good < 0:
        return [f"FAILS IN EVERY COMMIT back to {commits[-1][:9]}: it never passed in this history, or it needs a file "
                "git does not track (a virtual environment, .env, built output), which a worktree does not have.",
                "its last lines at HEAD:", *["    " + line for line in tails[0]], note]
    files = git(repo, "show", "--first-parent", "--name-only", "--format=", commits[bad]).splitlines()
    return [f"FIRST BAD: {git(repo, 'show', '-s', '--format=%h %ad %s', '--date=short', commits[bad])}",
            f"last good: {commits[good][:9]}   see the break: git show {commits[bad][:9]}",
            f"files it changed ({len(files)}): {', '.join(files[:12])}" + (" ..." if len(files) > 12 else ""),
            "the command's last lines there:", *["    " + line for line in tails[bad]], note]


def selftest() -> int:
    bad = []
    for count in range(1, 70):                               # every place a break can be, in histories of every length
        for broke in range(-1, count):                       # commits 0..broke fail; -1: none does
            asked = []
            got = search(count, lambda i: asked.append(i) or i > broke)
            want = (-1, 0) if broke < 0 else (broke, broke + 1 if broke + 1 < count else -1)
            if got[:2] != want or len(asked) != len(set(asked)) or got[2] != len(asked) or got[2] > 2 * count.bit_length() + 2:
                bad.append(f"{count} commits, broken {broke} back: got {got} after {len(asked)} runs, wanted {want}")
    repo = Path(tempfile.mkdtemp())
    git(repo, "init", "-q", "--template=")
    for key, val in (("core.hooksPath", os.devnull), ("core.autocrlf", "false"), ("core.safecrlf", "false"), ("commit.gpgsign", "false")):
        git(repo, "config", key, val)                        # 2026-12-04: the fixture takes nothing from the machine's git config
    for turn in range(1, 13):                                # commit 8 breaks it; four more commits follow
        (repo / "value.txt").write_text("broken\n" if turn >= 8 else "fine\n", encoding="utf-8")
        (repo / "part.py").write_text(f"OK = {int(turn < 8)}\n", encoding="utf-8")      # same size in every commit: a stale .pyc fits
        (repo / "log.txt").write_text(f"{turn}\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", f"change {turn}")
    (repo / "value.txt").write_text("uncommitted\n", encoding="utf-8")
    check = f'"{sys.executable}" -c "import sys; sys.exit(open(\'value.txt\').read() != \'fine\\n\')"'
    said = find(repo, check)
    bad += [f"the breaking commit was not found: {said[0]}"] * (not said[0].startswith("FIRST BAD") or not said[0].endswith("change 8"))
    bad += ["the changed files or the last good commit are not named"] * ("value.txt" not in said[2] or "last good" not in said[1])
    built = find(repo, f'"{sys.executable}" -c "import part, sys; sys.exit(not part.OK)"')
    bad += [f"a compiled file left by one run was used at another commit: {built[0]}"] * (not built[0].endswith("change 8"))
    bad += ["the folder being worked in was touched"] * ((repo / "value.txt").read_text(encoding="utf-8") != "uncommitted\n"
                                                         or git(repo, "status", "--porcelain") != "M value.txt")
    bad += ["the throwaway worktree was left behind"] * (git(repo, "worktree", "list").count("\n") != 0)
    bad += ["a command that passes at HEAD was not said to"] * (not find(repo, f'"{sys.executable}" -c "pass"')[0].startswith("PASSES AT HEAD"))
    bad += ["a command that never passes was given a commit"] * (not find(repo, f'"{sys.executable}" -c "import sys; sys.exit(3)"')[0].startswith("FAILS IN EVERY"))
    bad += ["a folder that is not a repo was searched"] * (not find(Path(tempfile.mkdtemp()), "true")[0].startswith("COULD NOT RUN"))
    for item in bad[:8]:
        print("  " + item)
    print("FIRST BAD FAILED" if bad else "FIRST BAD OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if not args or args[0].startswith("--"):
        print(__doc__.split("\n\n")[1])
        sys.exit(2)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    lines = find(Path(args[args.index("--repo") + 1] if "--repo" in args else "."), args[0],
                 int(args[args.index("--timeout") + 1]) if "--timeout" in args else 600)
    print("\n".join(lines))
    sys.exit(0 if lines[0].startswith("FIRST BAD") else 1)
