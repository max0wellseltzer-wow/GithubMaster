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
    repo = Path(repo).resolve()
    # Asked before the first write: the two lists under config/ and the settings (attack round 6 of the neural lace:
    # with `config` a link to a folder outside, the lists were written out there). place() never writes through a link.
    settings_merge.ready(repo, FILE, lines=(settings_merge.CHECKS, settings_merge.PROTECTED))
    settings_merge.place(HERE, repo, "check_gate.py")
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


def selftest() -> int:
    """--commits must not stop a hook another piece gave git: the fault found 2026-11-16, when installing
    the gate after graphify silently ended the graph's rebuild."""
    import tempfile

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / ".git" / "hooks" / "post-commit").write_text("#!/bin/sh\necho ran > ran.txt\n", encoding="utf-8", newline="\n")
        (repo / ".git" / "hooks" / "post-commit").chmod(0o755)       # as a hook git runs is, on Linux and macOS
        install(repo, commits=True)
        import os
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
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / ".git" / "hooks" / "pre-commit").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
        try:
            install(repo, commits=True)
            refused = False
        except SystemExit:
            refused = not (repo / ".githooks" / "pre-commit").exists()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:      # the plain install is whole or not at all,
        count = [0]                                                           # whatever lies where it writes

        def fresh() -> Path:
            count[0] += 1
            (Path(tmp) / str(count[0])).mkdir()
            return Path(tmp) / str(count[0])
        kinds = settings_merge.wrong_kinds(lambda r: install(r, ["python t.py"]), fresh)
        for line in kinds[:6]:
            print("  a wrong kind of thing where the gate's installer writes: " + line)
    if kinds:
        print("GATE INSTALL FAILED: half an install, or a write outside the repo")
        return 1
    print("GATE INSTALL " + ("OK" if ok and refused else "FAILED: " + ("a pre-commit hook of another piece was replaced"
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
