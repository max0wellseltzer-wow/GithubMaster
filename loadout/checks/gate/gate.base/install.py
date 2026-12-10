"""Install the gate (check_gate.py): the commands in config/checks.txt must pass before a session ends.

    python <GithubMaster>/loadout/checks/gate/gate.base/install.py <repo> [--check "<command>" ...] [--commits]

--check adds a command to the list, for example the repo's own tests.
--commits also makes git run the list before every commit (.githooks/pre-commit, core.hooksPath), so a
commit made by any route, by a session or by hand, meets the same checks. It refuses a repo that
already uses another hooks folder, and one that already has a pre-commit hook of its own. Hooks another
piece put in git's own folder (graphify's rebuild) are copied into .githooks, because git runs one hooks
folder and would silently stop running them.
Stacks on anything. Safe to run again; it only adds.

Every other check piece is installed through add() below, so each one is: a script copied into
.claude/hooks/, one line in the list, and the gate itself if it was not there yet.
"""

import argparse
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
PRE_COMMIT = f'#!/bin/sh\n# Installed by gate.base --commits. The list is config/checks.txt.\nexec python -S -B "{FILE}" --run\n'


def install(repo: Path, checks: list = (), commits: bool = False, by: str = "gate.base") -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / FILE
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "check_gate.py", dest)
    settings_merge.check(repo, list(checks), by)
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])
    if commits:
        have = subprocess.run(["git", "config", "core.hooksPath"], cwd=repo, capture_output=True, text=True).stdout.strip()
        if have not in ("", ".githooks"):
            raise SystemExit(f"REFUSED: {repo} already runs its git hooks from {have}.")
        hook = repo / ".githooks" / "pre-commit"
        was = repo / subprocess.run(["git", "rev-parse", "--git-path", "hooks"], cwd=repo, capture_output=True,
                                    text=True).stdout.strip()
        theirs = [old for old in (was / "pre-commit", hook) if old.is_file()
                  and old.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n") != PRE_COMMIT]
        if theirs:                 # the one hook the gate cannot carry: git runs one pre-commit, and this would be it
            raise SystemExit(f"REFUSED: {repo} already has a pre-commit hook ({theirs[0]}). --commits would replace it.")
        hook.parent.mkdir(exist_ok=True)
        # The same gate before a merge commit: git runs pre-commit for a commit only, so a merge slipped through
        # (2026-11-24: a merged fix broke two selftests and was pushed). And executable: on Linux and Mac git skips a
        # hook without the x bit, so a 644 hook was a gate that never ran there.
        for gate in (hook, hook.with_name("pre-merge-commit")):
            if not gate.is_file() or gate.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n") == PRE_COMMIT:
                gate.write_text(PRE_COMMIT, encoding="utf-8", newline="\n")
                gate.chmod(0o755)
        for other in was.glob("*") if was != hook.parent else []:   # git is about to stop running these: carry them
            if other.is_file() and other.suffix != ".sample" and not (hook.parent / other.name).exists():
                shutil.copy(other, hook.parent / other.name)      # copy, not copyfile: a hook that loses its x bit never runs
        subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=repo, check=True)
        settings_merge.append_lines(repo / ".gitattributes", [".githooks/* text eol=lf"])   # CRLF breaks a sh hook
        settings_merge.allow_new(repo, [".githooks/*", ".gitattributes"], "gate.base")
        settings_merge.merge(repo, deny=["Bash(git commit*--no-verify*)", "Bash(git commit -n*)",
                                         "Bash(git config*core.hooksPath*)"])


def add(repo: Path, script: Path, by: str, flags: str = "", needs: tuple = ()) -> None:
    """Install one check: copy `script` into .claude/hooks/, add its line to the list, install the gate.
    `needs` is (a file under .claude/hooks/ that must be there, the piece that installs it)."""
    repo = Path(repo).resolve()
    if needs and not (repo / HOOKS / needs[0]).is_file():
        raise SystemExit(f"REFUSED: {by} needs {needs[1]} installed first.")
    (repo / HOOKS).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(script, repo / HOOKS / script.name)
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
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # and it refuses to replace a pre-commit
        repo = Path(tmp)
        fresh(repo)
        (repo / ".git" / "hooks" / "pre-commit").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
        try:
            install(repo, commits=True)
            refused = False
        except SystemExit:
            refused = not (repo / ".githooks" / "pre-commit").exists()
    # What the installed check_gate.py does: run it, as a session's Stop hook and as --list / --run would.
    import importlib.util
    import json
    bad = []
    gitq = lambda r, *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=r, capture_output=True, text=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp).resolve()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        install(repo, [f'"{sys.executable}" -c "pass"'])
        if f'"{sys.executable}" -c "pass"' not in (repo / "config" / "checks.txt").read_text(encoding="utf-8"):
            bad.append("install did not write its check into config/checks.txt")
        gate = lambda *a, event=None: subprocess.run([sys.executable, "-S", "-B", str(repo / FILE), *a], cwd=repo, input=json.dumps(event or {}),
                                                    capture_output=True, text=True, encoding="utf-8")
        done = gate("--list")
        if done.returncode != 0 or "-c" not in done.stdout:
            bad.append("--list did not exit 0 and print the check")
        done = gate("--run")
        if done.returncode != 0 or "GATE OK (1 checks)" not in done.stdout or "ok      " not in done.stdout:
            bad.append("--run did not pass a passing check")
        (repo / "config" / "checks.txt").unlink()
        done = gate("--list")
        if done.returncode != 0 or "(no checks)" not in done.stdout:
            bad.append("--list without a checks file did not say (no checks)")
        failing = f'"{sys.executable}" -c "print(\'boom\'); raise SystemExit(1)"'
        (repo / "config" / "checks.txt").write_text(failing + "\n", encoding="utf-8")
        done = gate("--run")
        if done.returncode != 1 or "FAILED  " not in done.stdout or "GATE FAILED (1 checks)" not in done.stdout or "    boom" not in done.stdout:
            bad.append("--run did not fail a failing check with its output")
        event = {"session_id": "s1", "cwd": str(repo)}
        done = gate(event=event)
        if done.returncode != 2 or "CHECK FAILED" not in done.stderr or "sent back 1 of 8" not in done.stderr:
            bad.append("a Stop with a failing check and changes was not sent back (exit 2)")
        if not (repo / ".git" / "gate-sent-back.json").is_file():
            bad.append("the sent-back count was not kept in the git folder")
        for turn in range(2, 10):
            done = gate(event={**event, "stop_hook_active": True})
            if turn == 2 and "sent back 2 of 8" not in done.stderr:
                bad.append("the sent-back count did not rise on a continuation")
        if done.returncode != 0 or '"continue": false' not in done.stdout:
            bad.append("after 8 sends back the gate did not shut the response down")
        gitq(repo, "add", "-A")
        gitq(repo, "commit", "-qm", "t")
        done = gate(event=event)
        if done.returncode != 0 or done.stderr:
            bad.append("a Stop on a clean tree was checked")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # a worktree's .git is a file: read, not asked of git
        folder = Path(tmp).resolve()
        (folder / ".git").write_text(f"gitdir: {folder / 'real'}\n", encoding="utf-8")
        spec = importlib.util.spec_from_file_location("check_gate_copy", HERE / "check_gate.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.ROOT = folder
        if module.git_folder() != folder / "real":
            bad.append("git_folder did not read the gitdir: line of a .git file")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # add(): needs, and the line in the list
        repo = Path(tmp).resolve()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        try:
            add(repo, HERE / "check_gate.py", "t", needs=("x.py", "piece x"))
            bad.append("add did not refuse when the file it needs was missing")
        except SystemExit:
            pass
        (repo / HOOKS).mkdir(parents=True)
        (repo / HOOKS / "x.py").write_text("", encoding="utf-8")
        try:
            add(repo, HERE / "check_gate.py", "t", needs=("x.py", "piece x"))
        except SystemExit:
            bad.append("add refused although the file it needs was there")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # --commits: another hooks folder, and hooks already there
        repo = Path(tmp).resolve()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "config", "core.hooksPath", "elsewhere"], cwd=repo, check=True)
        try:
            install(repo, commits=True)
            bad.append("--commits did not refuse a repo that runs its hooks from another folder")
        except SystemExit:
            pass
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp).resolve()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / ".githooks").mkdir()
        (repo / ".githooks" / "pre-merge-commit").write_text("#!/bin/sh\necho mine\n", encoding="utf-8", newline="\n")
        (repo / ".githooks" / "post-commit").write_text("mine\n", encoding="utf-8", newline="\n")
        (repo / ".git" / "hooks" / "post-commit").write_text("theirs\n", encoding="utf-8", newline="\n")
        (repo / ".git" / "hooks" / "x.sample").write_text("sample\n", encoding="utf-8", newline="\n")
        install(repo, commits=True)
        if "mine" not in (repo / ".githooks" / "pre-merge-commit").read_text(encoding="utf-8"):
            bad.append("--commits replaced a pre-merge-commit hook that was not the gate's")
        if (repo / ".githooks" / "post-commit").read_text(encoding="utf-8") != "mine\n" or list((repo / ".githooks").glob("*.sample")):
            bad.append("--commits copied over a hook already in .githooks, or copied a .sample")
    for line in bad:
        print("  " + line)
    print("GATE INSTALL " + ("OK" if ok and refused and not bad else "FAILED: " + ("a hook git ran before --commits no longer runs" if not ok
                                                                         else "a pre-commit hook of another piece was replaced" if not refused
                                                                         else "check_gate.py or add() misbehaves")))
    return 0 if ok and refused and not bad else 1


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
