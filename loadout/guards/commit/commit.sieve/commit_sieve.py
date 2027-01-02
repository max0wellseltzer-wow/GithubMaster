"""Commits another agent makes are kept only if the repo's own checks still pass and no commit holds a secret.

    python .claude/hooks/commit_sieve.py [--rounds N --task TEXT] -- COMMAND...     runs the command, then judges
    python .claude/hooks/commit_sieve.py --since REV                                judges the commits after REV
    python commit_sieve.py --selftest

    python .claude/hooks/commit_sieve.py --rounds 2 --task "fix the date bug" -- aider --message {task} \\
        --no-auto-lint --no-auto-test --no-suggest-shell-commands --analytics-disable app.py

An agent that commits each of its own edits (Aider skips git's hooks unless told otherwise) leaves commits that no
guard or gate has read. Here every new commit is judged: its added lines by secrets.githook's own test; the tree by
the commands of config/checks.txt AS THEY STOOD BEFORE the agent ran, so a commit cannot weaken the list that judges
it; and the changed files by tests.syntax. Each check runs in a throwaway worktree of the commit. What fails already
before the agent's commits is not held against them, and is named. The branch is moved back (git reset --keep) to the
last commit that passes, before the first that holds a secret; everything taken back stays at refs/sieve/<sha>
(a secret too: it is in this clone, not in the branch). --task replaces {task} in the command; after a refusal the
command runs again with the failure added to the task, up to --rounds times in all.
Exit 0: all kept. 1: something was taken back. 2: nothing judged or moved, and the reason is said (uncommitted
changes, a merge commit, another branch, history rewritten). Uncommitted work the agent leaves is named, not touched.
A check that needs files git does not track (node_modules, a venv inside the repo) fails in the worktree both before
and after, so it is reported as not judged. The command runs with whatever rights it asks for: this judges commits,
it is no sandbox. nearest: gate.base (judges the last tree, takes nothing back); secrets.githook (skipped by
--no-verify). The loop idea is Aider's (Apache-2.0): commit each edit, send the failure back. Cost every session: 0
(on demand); checks run once when all is well. Measured 2027-01-01 on 13 cases written after the
code (11 with a fault): the branch ended right in 10 (9 before one fix they showed); commits with hooks skipped (Aider's
default) 2; secrets.githook with gate.base 3. Standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)       # in the repo; beside the copies once installed
sys.path[:0] = [str(HERE)] + ([str(LOADOUT / piece) for piece in (
    "kits", "guards/secrets/secrets.githook", "guards/secrets/secrets.write", "kits/test/tests/tests.syntax",
    "checks/gate/gate.base")] if LOADOUT else [])
import check_gate as gate  # noqa: E402
import hookkit as kit  # noqa: E402
import secrets_githook as secrets  # noqa: E402
import syntax_check as syntax  # noqa: E402

TAIL = 1500      # characters of one failure handed on


class Refused(Exception):
    """Nothing is judged or moved; the message says why."""


def must(top: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=top, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise Refused(f"git {args[0]} failed: {done.stderr.strip()[:300]}")
    return done.stdout.strip()


def uncommitted(top: Path) -> str:
    return must(top, "status", "--porcelain", "--untracked-files=no")


def leaks(top: Path, sha: str) -> list:
    diff = must(top, "diff", "-U0", "--no-color", "--text", "--no-textconv", "--no-ext-diff", "--src-prefix=a/",
                "--dst-prefix=b/", "--diff-filter=AMR", f"{sha}^", sha)
    return secrets.githook_found(diff)


@contextlib.contextmanager
def worktree(top: Path, sha: str):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as box:
        tree, no_hooks = Path(box) / "tree", Path(box) / "no-hooks"
        no_hooks.mkdir()
        must(top, "-c", f"core.hooksPath={no_hooks}", "worktree", "add", "--quiet", "--detach", str(tree), sha)
        try:
            yield tree
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=top, capture_output=True)


def failures(top: Path, sha: str, commands: list, files: list) -> dict:
    """{what failed: what it said} for one commit: the repo's checks, then the changed files themselves."""
    found = {}
    with worktree(top, sha) as tree:
        for name in files:                                  # first, before a check can rewrite them
            path = tree / name
            if said := syntax.problem(path):
                found[f"syntax {name}"] = said
            elif said := getattr(syntax, "unbound", lambda _path: "")(path):      # where tests.syntax knows names
                found[f"undefined name {name}"] = said
        gate.ROOT = tree
        for command in commands:
            passed, said = gate.run(command)
            if not passed:
                found[command] = said[-TAIL:]
    return found


def checks_at(top: Path, sha: str) -> list:
    """The commands config/checks.txt held at one commit; none where it had no such file."""
    done = subprocess.run(["git", "show", f"{sha}:{gate.CHECKS}"], cwd=top, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    lines = [] if done.returncode else [line.strip() for line in done.stdout.splitlines()]
    return [line for line in lines if line and not line.startswith("#")]


def judge(top: Path, base: str) -> tuple:
    """(commit to keep up to, the commits, why the rest goes: [lines], checks that failed before: [names])."""
    tip = must(top, "rev-parse", "HEAD")
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, tip], cwd=top, capture_output=True).returncode:
        raise Refused(f"HEAD no longer descends from {base[:9]}: history was rewritten")
    commits = must(top, "rev-list", "--reverse", f"{base}..{tip}").split()
    if not commits:
        return base, [], [], []
    if must(top, "rev-list", "--merges", f"{base}..{tip}"):
        raise Refused("the new commits hold a merge: only a straight line of commits is judged")
    why, limit = [], len(commits)
    for at, sha in enumerate(commits):
        if found := leaks(top, sha):
            why += [f"commit {sha[:9]} adds a secret: {name} ({what}). Read it from an env var instead."
                    for name, what in found]
            limit = at
            break
    commands = checks_at(top, base)
    files = must(top, "diff", "--name-only", "--no-renames", "--diff-filter=AM", base, tip).splitlines()
    chain = [base] + commits[:limit]
    at_base = None                                          # run only when something fails: checks cost time
    for at in range(limit, 0, -1):
        found = failures(top, chain[at], commands, files)
        if found and at_base is None:
            at_base = failures(top, base, commands, files)
        new = {what: said for what, said in found.items() if what not in (at_base or {})}
        if not new:
            return chain[at], commits, why, sorted(found)
        if at == limit:
            why += [f"{what} fails at {chain[at][:9]}:\n{said}" for what, said in new.items()]
    return base, commits, why, sorted(at_base or {})


def sieve(top: Path, base: str) -> tuple:
    """Judge what came after base and take back what does not pass: (exit code, what to say)."""
    left = uncommitted(top)
    tip = must(top, "rev-parse", "HEAD")
    good, commits, why, before = judge(top, base)
    said = [f"[commit.sieve] not judged, it fails before these commits too: {what}" for what in before]
    said += [f"[commit.sieve] left uncommitted, not judged:\n{left}"] if left else []
    if good == tip:
        return 0, "\n".join(said + [f"[commit.sieve] kept {len(commits)} commit(s)"])
    must(top, "update-ref", f"refs/sieve/{tip[:12]}", tip)
    must(top, "reset", "--quiet", "--keep", good)
    kept = commits.index(good) + 1 if good in commits else 0
    said += [f"[commit.sieve] {line}" for line in why]
    said += [f"[commit.sieve] kept {kept} of {len(commits)} commit(s); the rest is at refs/sieve/{tip[:12]}"]
    return 1, "\n".join(said)


def run(top: Path, command: list, task: str, rounds: int) -> int:
    if command and "{task}" not in " ".join(command) and rounds > 1:
        raise Refused("--rounds needs {task} in the command, or the failure has nowhere to go")
    program = shutil.which(command[0]) if command else None
    if not program:
        raise Refused(f"no program {command[0]!r}" if command else "no command after --")
    asked = task
    for _round in range(max(1, rounds)):
        if uncommitted(top):
            raise Refused("there are uncommitted changes: commit or stash them first")
        base, branch = must(top, "rev-parse", "HEAD"), must(top, "rev-parse", "--symbolic-full-name", "HEAD")
        done = subprocess.run([program, *[part.replace("{task}", asked) for part in command[1:]]], cwd=top)
        if must(top, "rev-parse", "--symbolic-full-name", "HEAD") != branch:
            raise Refused(f"the command left another branch checked out than {branch}")
        code, said = sieve(top, base)
        print(said + (f"\n[commit.sieve] the command itself exited {done.returncode}" if done.returncode else ""))
        if not code:
            return 0
        asked = f"{task}\n\nThe last attempt was taken back. Fix this and do the task again:\n{said}"
    return 1


def main(argv: list) -> int:
    cut = argv.index("--") if "--" in argv else len(argv)
    ask = argparse.ArgumentParser(prog="commit_sieve.py", description=__doc__.splitlines()[0])
    ask.add_argument("--since", help="judge the commits after this one; run no command")
    ask.add_argument("--task", default="", help="replaces {task} in the command")
    ask.add_argument("--rounds", type=int, default=1, help="runs of the command at most")
    args = ask.parse_args(argv[:cut])
    try:
        top = Path(must(Path.cwd(), "rev-parse", "--show-toplevel"))
        if not args.since:
            return run(top, argv[cut + 1:], args.task, args.rounds)
        if uncommitted(top):
            raise Refused("there are uncommitted changes: commit or stash them first")
        code, said = sieve(top, must(top, "rev-parse", "--verify", f"{args.since}^{{commit}}"))
        print(said)
        return code
    except Refused as why:
        print(f"[commit.sieve] nothing moved: {why}", file=sys.stderr)
        return 2


def selftest() -> int:
    import contextlib as around
    import io
    import os
    token = "ghp_" + "a" * 36
    check = f'"{sys.executable}" -B check.py'
    agent = Path(tempfile.mkdtemp()) / "agent.py"       # a stand-in agent: writes a file and commits past every hook
    agent.write_text("import subprocess, sys\nfrom pathlib import Path\n"
                     "Path('app.py').write_text('X = 2\\n' if 'taken back' in sys.argv[1] else 'X = 1\\n')\n"
                     "subprocess.run(['git', 'commit', '-qam', 'edit', '--no-verify'], capture_output=True)\n", encoding="utf-8")

    def repo(**extra) -> Path:
        top = kit.sandbox()
        kit.git(top, "config", "core.autocrlf", "false")      # the machine's line-end settings make `git add` refuse a plain file
        kit.git(top, "config", "core.safecrlf", "false")
        files = {"config/checks.txt": check + "\n", "check.py": "import app, sys\nsys.exit(app.X != 2)\n",
                 "app.py": "X = 2\n", **extra}
        commit(top, files)
        return top

    def commit(top: Path, files: dict) -> str:
        for name, text in files.items():
            (top / name).parent.mkdir(parents=True, exist_ok=True)
            (top / name).write_text(text, encoding="utf-8")
        kit.git(top, "add", "-A")
        kit.git(top, "commit", "-q", "--no-verify", "-m", "x")
        return head(top)

    head = lambda top: kit.git(top, "rev-parse", "HEAD").strip()  # noqa: E731

    def after(top: Path, *steps: dict) -> tuple:
        base = head(top)
        made = [commit(top, files) for files in steps]
        code, said = sieve(top, base)
        return code, said, base, made

    bad = []
    top = repo()
    code, said, base, made = after(top, {"new.py": "Y = 1\n"})
    bad += [f"a clean commit was taken back: {said}"] * (code != 0 or head(top) != made[0])
    code, said, base, made = after(top, {"b.py": "Y = 1\n"}, {"app.py": "X = 3\n"}, {"c.py": "Y = 1\n"})
    bad += [f"a failing check did not cut back to the last passing commit: {said}"] * (code != 1 or head(top) != made[0])
    bad += ["what was taken back was not kept under refs/sieve"] * (made[2] not in kit.git(top, "for-each-ref", "refs/sieve"))
    code, said, base, made = after(repo(), {"app.py": "X = 3\n"}, {"app.py": "X = 2\n# fixed\n"})
    bad += [f"a broken commit fixed by the next was not kept: {said}"] * (code != 0)
    top = repo()
    code, said, base, made = after(top, {"b.py": "Y = 1\n"}, {"key.py": f"K = '{token}'\n"}, {"key.py": "K = ''\n"})
    bad += [f"a secret removed later stayed in the branch: {said}"] * (head(top) != made[0])
    bad += ["the secret was echoed, or its file not named"] * (token in said or "key.py (GitHub token)" not in said)
    top = repo()
    code, said, base, made = after(top, {"config/checks.txt": "# none\n", "app.py": "X = 3\n"})
    bad += [f"a commit that weakened the check list passed: {said}"] * (head(top) != base)
    top = repo()
    code, said, base, made = after(top, {"loose.py": "def f(:\n"})
    bad += [f"a file that does not parse passed: {said}"] * (head(top) != base or "loose.py" not in said)
    top = repo()
    code, said, base, made = after(top, {"notes.md": "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> x\n"})
    bad += [f"a committed conflict marker passed: {said}"] * (head(top) != base)
    top = repo(**{"app.py": "X = 9\n"})
    code, said, base, made = after(top, {"b.py": "Y = 1\n"})
    bad += [f"a check failing before was held against a clean commit: {said}"] * (code != 0 or "not judged" not in said)

    top = repo()
    (top / "app.py").write_text("X = 2\n# mine\n", encoding="utf-8")
    old, out = Path.cwd(), io.StringIO()
    try:
        os.chdir(top)
        with around.redirect_stdout(out), around.redirect_stderr(out):
            dirty = main(["--", sys.executable, str(agent), "{task}"])
            bad += ["uncommitted work of the owner was not refused"] * (dirty != 2 or "# mine" not in (top / "app.py").read_text())
            kit.git(top, "checkout", "-q", "app.py")
            base = head(top)
            looped = main(["--rounds", "2", "--task", "set X", "--", sys.executable, str(agent), "{task}"])
        bad += [f"the failure was not sent back for a second round: {out.getvalue()}"] * (
            looped != 0 or "kept 0 of 1" not in out.getvalue() or (top / "app.py").read_text() != "X = 2\n")
        with around.redirect_stdout(out), around.redirect_stderr(out):
            kit.git(top, "commit", "-q", "--amend", "--no-verify", "-m", "other")
            rewritten = main(["--since", head(top) + "~0"]), main(["--since", base + "0"])
        bad += [f"--since answered {rewritten}"] * (rewritten != (0, 2))
    finally:
        os.chdir(old)
    top = repo()
    base = head(top)
    commit(top, {"b.py": "Y = 1\n"})
    kit.git(top, "reset", "-q", "--keep", base)
    other = commit(top, {"c.py": "Y = 1\n"})
    try:
        judge(top, kit.git(top, "rev-parse", "HEAD@{2}").strip())
        bad += ["rewritten history was judged"]
    except Refused:
        pass
    bad += ["a refused judgement moved HEAD"] * (head(top) != other)
    bad += ["a worktree was left behind"] * (len(kit.git(top, "worktree", "list").splitlines()) != 1)
    return kit.report("COMMIT SIEVE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
