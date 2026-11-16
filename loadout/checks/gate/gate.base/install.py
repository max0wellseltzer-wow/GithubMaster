"""Install the gate (check_gate.py): the commands in config/checks.txt must pass before a session ends.

    python C:/GithubMaster/loadout/checks/gate/gate.base/install.py <repo> [--check "<command>" ...] [--commits]

--check adds a command to the list, for example the repo's own tests.
--commits also makes git run the list before every commit (.githooks/pre-commit, core.hooksPath), so a
commit made by any route, by a session or by hand, meets the same checks. It refuses a repo that
already uses another hooks folder.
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
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

HOOKS = ".claude/hooks/"
FILE = HOOKS + "check_gate.py"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}"'
PRE_COMMIT = f'#!/bin/sh\n# Installed by gate.base --commits. The list is config/checks.txt.\nexec python -S -B "{FILE}" --run\n'


def install(repo: Path, checks: list = (), commits: bool = False, by: str = "gate.base") -> None:
    repo = Path(repo).resolve()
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
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(PRE_COMMIT, encoding="utf-8", newline="\n")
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


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--check", action="append", default=[], help="a command that must pass before a session ends")
    ap.add_argument("--commits", action="store_true", help="git also runs the list before every commit")
    a = ap.parse_args()
    install(a.repo, a.check, a.commits)
    print("gate.base installed")
