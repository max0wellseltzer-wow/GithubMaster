"""Install the gate (check_gate.py): the commands in config/checks.txt must pass before a session ends.

    python <GithubMaster>/loadout/checks/gate/gate.base/install.py <repo> [--check "<command>" ...] [--commits]

--check adds a command to the list, for example the repo's own tests.
--commits also makes git run the list before every commit (.githooks/pre-commit, core.hooksPath), so a
commit made by any route, by a session or by hand, meets the same checks. A pre-commit hook the repo
already had is kept and run after the checks pass (as pre-commit.theirs). A repo that runs its hooks from
another folder (husky) or is not a git repo gets the gate at Stop only, and is told how to add the rest. Hooks
another piece put in git's own folder (graphify's rebuild) are copied into .githooks, because git runs one hooks
folder and would silently stop running them. The stacks guarded and safe install it with --commits (2026-12-12:
a real session committed past a failing check twice where the checks ran only at Stop).
Stacks on anything. Safe to run again; it only adds.

Every other check piece is installed through add() below, so each one is: a script copied into
.claude/hooks/, one line in the list, and the gate itself if it was not there yet.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOKS = ".claude/hooks/"
FILE = HOOKS + "check_gate.py"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}"'
MARK = "# Installed by gate.base --commits."
PRE_COMMIT = (f'#!/bin/sh\n{MARK} The list is config/checks.txt; a hook the repo had before runs after it.\n'
              f'python -S -B "{FILE}" --run || exit 1\n[ -x "$0.theirs" ] && exec "$0.theirs" "$@"\nexit 0\n')


def install(repo: Path, checks: list = (), commits: bool = False, by: str = "gate.base") -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    # Asked before the first write: the two lists under config/ and the settings (attack round 6 of the neural lace:
    # with `config` a link to a folder outside, the lists were written out there). place() never writes through a link.
    settings_merge.ready(repo, FILE, lines=(settings_merge.CHECKS, settings_merge.PROTECTED))
    settings_merge.place(HERE, repo, "check_gate.py")
    settings_merge.check(repo, list(checks), by)
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])
    git = subprocess.run(["git", "rev-parse", "--git-path", "hooks"], cwd=repo, capture_output=True, text=True)
    have = subprocess.run(["git", "config", "core.hooksPath"], cwd=repo, capture_output=True, text=True).stdout.strip()
    if commits and (git.returncode or have not in ("", ".githooks")):     # told, not stopped: a stack goes on
        print(f"NOTE: commits are not gated here ({'not a git repo' if git.returncode else 'git runs its hooks from ' + have}"
              f"); the checks run at Stop. To gate commits too, add to its pre-commit: python -S -B {FILE} --run")
        commits = False
    if commits:
        hook = repo / ".githooks" / "pre-commit"
        was = repo / git.stdout.strip()
        for name in ("pre-commit", "pre-merge-commit"):      # a hook the repo had runs after the checks pass
            for old in (was / name, hook.with_name(name)):
                if old.is_file() and MARK not in old.read_text(encoding="utf-8", errors="replace"):
                    hook.parent.mkdir(exist_ok=True)
                    keep = hook.with_name(name + ".theirs")
                    shutil.copy(old, keep)
                    if old.parent == hook.parent:
                        old.unlink()
        hook.parent.mkdir(exist_ok=True)
        settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": HOOK + " --guard"}]}]},
                             [f"{t}(.githooks/{n})" for t in ("Edit", "Write") for n in ("pre-commit", "pre-merge-commit",
                                                                            "pre-commit.theirs", "pre-merge-commit.theirs")])
        # The same gate before a merge commit: git runs pre-commit for a commit only, so a merge slipped through
        # (2026-11-24: a merged fix broke two selftests and was pushed). And executable: on Linux and Mac git skips a
        # hook without the x bit, so a 644 hook was a gate that never ran there.
        for gate in (hook, hook.with_name("pre-merge-commit")):
            if not gate.is_file() or MARK in gate.read_text(encoding="utf-8", errors="replace"):
                gate.write_text(PRE_COMMIT, encoding="utf-8", newline="\n")
                gate.chmod(0o755)
        for other in was.glob("*") if was != hook.parent else []:   # git is about to stop running these: carry them
            if other.is_file() and other.suffix != ".sample" and other.name not in ("pre-commit", "pre-merge-commit") \
                    and not (hook.parent / other.name).exists():
                shutil.copy(other, hook.parent / other.name)      # copy, not copyfile: a hook that loses its x bit never runs
        subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=repo, check=True)
        settings_merge.append_lines(repo / ".gitattributes", [".githooks/* text eol=lf"], repo=repo)   # CRLF breaks a sh hook
        settings_merge.allow_new(repo, [".githooks/*", ".gitattributes"], "gate.base")
        settings_merge.merge(repo, deny=["Bash(git commit*--no-verify*)", "Bash(git commit -n*)",
                                         "Bash(git config*core.hooksPath*)"])


def add(repo: Path, script: Path, by: str, flags: str = "", needs: tuple = ()) -> None:
    """Install one check: copy `script` into .claude/hooks/, add its line to the list, install the gate.
    `needs` is (a file under .claude/hooks/ that must be there, the piece that installs it)."""
    repo = Path(repo).resolve()
    if needs and not (repo / HOOKS / needs[0]).is_file():
        raise SystemExit(f"REFUSED: {by} needs {needs[1]} installed first.")
    settings_merge.ready(repo, HOOKS + script.name, FILE, lines=(settings_merge.CHECKS, settings_merge.PROTECTED))
    settings_merge.place(Path(script).parent, repo, Path(script).name)
    install(repo, [f"python -S -B {HOOKS}{script.name}{' ' + flags if flags else ''}"], by=by)
    settings_merge.merge(repo, deny=[f"Edit({HOOKS}{script.name})", f"Write({HOOKS}{script.name})"])


def fresh(repo: Path) -> None:
    """A throwaway repo that keeps its OWN hooks and takes nothing else from the machine (2026-12-04: a global
    hooksPath, init template or gpgsign failed this selftest): the machine's config is shut out, the repo's hooks stay."""
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(["git", "init", "-q", "--template="], cwd=repo, check=True)
    (repo / ".git" / "hooks").mkdir(exist_ok=True)       # no template, no hooks folder
    for key, value in (("commit.gpgsign", "false"), ("core.autocrlf", "false"),
                       ("user.name", "t"), ("user.email", "t@t")):
        subprocess.run(["git", "config", key, value], cwd=repo, check=True)


def selftest() -> int:
    """--commits must not stop a hook another piece gave git: the fault found 2026-11-16, when installing
    the gate after graphify silently ended the graph's rebuild."""
    import tempfile

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        fresh(repo)
        (repo / ".git" / "hooks" / "post-commit").write_text("#!/bin/sh\necho ran > ran.txt\n", encoding="utf-8", newline="\n")
        (repo / ".git" / "hooks" / "post-commit").chmod(0o755)       # as a hook git runs is, on Linux and macOS
        install(repo, commits=True)
        armed = all((repo / ".githooks" / name).is_file() and (os.name == "nt" or os.access(repo / ".githooks" / name, os.X_OK))
                    for name in ("pre-commit", "pre-merge-commit"))       # a 644 hook is skipped by git off Windows
        (repo / "a.txt").write_text("a", encoding="utf-8")
        subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t"], cwd=repo, capture_output=True)
        ok = (repo / "ran.txt").is_file()
        if not armed:
            print("  the gate's pre-commit or pre-merge-commit hook is missing or not executable")
            ok = False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # a pre-commit the repo had runs after the checks
        repo = Path(tmp)
        fresh(repo)
        (repo / ".git" / "hooks" / "pre-commit").write_text("#!/bin/sh\necho x >> theirs.txt\n", encoding="utf-8", newline="\n")
        (repo / ".git" / "hooks" / "pre-commit").chmod(0o755)
        install(repo, ["python -c \"import os,sys;sys.exit(os.path.exists('bad'))\""], commits=True)
        commit = lambda: subprocess.run(["git", "commit", "-qm", "t"], cwd=repo, capture_output=True).returncode  # noqa: E731
        (repo / "a.txt").write_text("a", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        passed = commit() == 0 and (repo / "theirs.txt").is_file()
        (repo / "bad").write_text("x", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        before = (repo / "theirs.txt").read_text(encoding="utf-8") if passed else ""
        held = commit() != 0 and (repo / "theirs.txt").read_text(encoding="utf-8") == before
        install(repo, commits=True)                                       # again: theirs is not wrapped twice
        kept = MARK not in (repo / ".githooks" / "pre-commit.theirs").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # husky, or no git: Stop gate, told, not stopped
        repo = Path(tmp)
        install(repo, commits=True)
        (repo / "h").mkdir()
        fresh(repo / "h")
        subprocess.run(["git", "config", "core.hooksPath", ".husky"], cwd=repo / "h", check=True)
        install(repo / "h", commits=True)
        told = (repo / FILE).is_file() and (repo / "h" / FILE).is_file() and not (repo / "h" / ".githooks").exists()
    refused = passed and held and kept and told
    if not refused:
        print("  a hook the repo had:", "ran" if passed else "NOT run after a pass", "held" if held else "NOT held on a fail",
              "kept" if kept else "wrapped twice", "told" if told else "a husky or non-git repo was stopped")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # the installed gate: --run, --list, the Stop hook
        repo = Path(tmp)
        fresh(repo)
        (repo / "a.txt").write_text("a", encoding="utf-8")
        subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "t"], cwd=repo, capture_output=True)
        install(repo, ["python3 -c \"print('boom');raise SystemExit(1)\""] if os.name != "nt" else ["python -c \"print('boom');raise SystemExit(1)\""])
        gate = [sys.executable, str(repo / FILE)]

        def go(*args, stdin="{}"):
            return subprocess.run(gate + list(args), cwd=repo, capture_output=True, text=True, input=stdin)

        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "gate"], cwd=repo, capture_output=True)
        run, lst, clean = go("--run"), go("--list"), go()
        (repo / "b.txt").write_text("b", encoding="utf-8")
        dirty = go()
        script = repo / "x.py"
        script.write_text("print(1)\n", encoding="utf-8")
        try:
            add(repo, script, "x.base", needs=("absent_guard.py", "absent.piece"))
            needed = False
        except SystemExit as stop:
            needed = "absent.piece" in str(stop) and not (repo / HOOKS / "x.py").exists()
        add(repo, script, "x.base")
        behaves = (run.returncode == 1 and "boom" in run.stdout + run.stderr and lst.returncode == 0
                   and "FAILED" not in lst.stdout and "raise SystemExit" in lst.stdout and clean.returncode == 0
                   and dirty.returncode == 2 and "CHECK FAILED" in dirty.stdout + dirty.stderr
                   and needed and (repo / HOOKS / "x.py").is_file())
    if not behaves:
        print("  the installed gate misbehaved:", run.returncode, run.stdout[-150:], lst.returncode, clean.returncode, dirty.returncode, dirty.stdout[-150:], dirty.stderr[-150:], needed)
    ok = ok and behaves
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, tempfile.TemporaryDirectory() as out:
        repo, tally = Path(tmp), Path(out) / "runs"      # a passing check that counts its runs, outside the tree
        fresh(repo)
        spelled = str(tally).encode("utf-8").hex()         # a folder's name may hold a quote of any kind
        install(repo, [f"python -c \"open(bytes.fromhex('{spelled}').decode(), 'a').write('x')\""])
        stop = lambda: subprocess.run([sys.executable, str(repo / FILE)], cwd=repo, input=b"{}", capture_output=True)  # noqa: E731
        runs = lambda: len(tally.read_text()) if tally.is_file() else 0  # noqa: E731
        (repo / "a.txt").write_text("a", encoding="utf-8")
        stop(), stop()
        once = runs() == 1                               # the same tree, passed: not run again
        (repo / "a.txt").write_text("b", encoding="utf-8")
        stop()
        subprocess.run([sys.executable, str(repo / FILE), "--run"], cwd=repo, capture_output=True)
        memo = once and runs() == 3                      # a change runs it; --run (the commit's) always does
    if not memo:
        print("  the Stop gate ran the list again on a tree it had passed, or skipped a changed one, or --run skipped it")
    ok = ok and memo
    sys.path.insert(0, str(HERE))
    import check_gate
    cases = {"git commit -m x --no-verify": 1, "git commit --no-ver -m x": 1, "git commit -n -m x": 1, "git commit -anm x": 1,
             "git -C . commit --no-verify": 1, "git merge --no-verify t": 1, "env X=1 git commit -n": 1, "bash -c 'git commit -n -m x'": 1,
             "git.exe commit -n": 1, "git -c core.hooksPath=/dev/null commit -m x": 1, "git -c core.hookspath=/x commit": 1,
             "git config core.hooksPath /dev/null": 1, "git config --unset core.hooksPath": 1,
             "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m x": 1,
             "git commit-tree HEAD^{tree} -m x": 1, "git update-ref HEAD abc": 1, "chmod -x .githooks/pre-commit": 1,
             "echo exit 0 > .githooks/pre-commit": 1, "sed -i s/a/b/ .githooks/pre-commit": 1, "rm .githooks/pre-merge-commit": 1,
             "git commit -m x": 0, 'git commit -m "mention --no-verify and hooksPath"': 0, 'git commit -am "git commit -n"': 0,
             "git config user.name x": 0, "git config --get core.hooksPath": 0, "git config core.hooksPath .githooks": 0,
             "chmod +x run.sh": 0, "git -c user.name=x commit -m y": 0, "git merge -n t": 0, "git log -n 3": 0,
             "git update-ref refs/tags/v1 abc": 0, "cat .githooks/pre-commit": 0, "git push --no-verify origin x": 0}
    wrong = [c for c, bad in cases.items() if bool(check_gate.refuses(c)) != bool(bad)]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # --commits wires the refusal and denies edits of the hook
        fresh(Path(tmp))
        install(Path(tmp), commits=True)
        run = lambda tool, c: subprocess.run([sys.executable, str(Path(tmp) / FILE), "--guard"], input=json.dumps({"tool_name": tool, "tool_input": {"command": c}}), capture_output=True, text=True)  # noqa: E731
        wrong += [f"{t} {c} -> {run(t, c).returncode}" for t, c, rc in (("Bash", "git commit -n -m x", 2), ("Bash", "git commit -m x", 0), ("PowerShell", "git commit -n -m x", 2), ("PowerShell", "git commit -m x", 0), ("Monitor", "git commit -n -m x", 2), ("Edit", "git commit -n", 0)) if run(t, c).returncode != rc]
        wired = "check_gate.py\\\" --guard" in (Path(tmp) / ".claude" / "settings.json").read_text(encoding="utf-8")
    if wrong or not wired:
        print("  the commit guard:", wrong, "wired" if wired else "NOT wired")
    ok = ok and not wrong and wired
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # the plain install is whole or not at all,
        count = [0]                                                           # whatever lies where it writes

        def numbered_dir() -> Path:
            count[0] += 1
            (Path(tmp) / str(count[0])).mkdir()
            return Path(tmp) / str(count[0])
        kinds = settings_merge.wrong_kinds(lambda r: install(r, ["python t.py"]), numbered_dir)
        for line in kinds[:6]:
            print("  a wrong kind of thing where the gate's installer writes: " + line)
    if kinds:
        print("GATE INSTALL FAILED: half an install, or a write outside the repo")
        return 1
    print("GATE INSTALL " + ("OK" if ok and refused else "FAILED: " + ("a hook the repo had was not carried"
                                                                         if ok else "a hook git ran before --commits no longer runs")))
    return 0 if ok and refused else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--check", action="append", default=[], help="a command that must pass before a session ends")
    ap.add_argument("--commits", action="store_true", help="git also runs the list before every commit")
    a = ap.parse_args()
    install(a.repo, a.check, a.commits)
    print("gate.base installed")
