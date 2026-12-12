"""A GithubMaster stack applied to any repo: `stack:<stack> on <repo spec>`. Answers "does this stack hold there?"

    stack:lean on .                                         GithubMaster itself, with the lean stack
    stack:safe on https://github.com/pallets/markupsafe@3.0.2
    stack:plain on /some/folder

The repo is made by subjects/repo.py (a clone with no remote), then loadout/applyGHM.py applies the stack the
way a real workspace gets it. Without ` on `, the stack goes on a fresh empty project.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[2]


def apply(stack: str, folder: Path, without: tuple = ()) -> None:
    """Apply `stack` to `folder`; `without` names pieces to leave out (applyGHM's --without), for finding which
    piece of a stack does what."""
    done = subprocess.run([sys.executable, "-B", str(GHM / "loadout" / "applyGHM.py"), str(folder), stack,
                           *(part for piece in without for part in ("--without", piece))],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise RuntimeError(f"applyGHM {stack}: {(done.stderr or done.stdout).strip()[-300:]}")


def make(spec: str, into: Path) -> Path:
    spec = " " + spec.strip()                    # `stack: on x` (no name) must not read as a stack called "on"
    stack, sep, target = spec.partition(" on ")
    stack = stack.strip()
    if not stack:
        raise ValueError("stack: needs a stack name, e.g. `stack:lean on .`")
    if sep:
        loaded = importlib.util.spec_from_file_location("lab_subject_repo_for_stack", HERE / "repo.py")
        repo = importlib.util.module_from_spec(loaded)
        loaded.loader.exec_module(repo)
        repo.make(target.strip(), into)
    else:
        into.mkdir(parents=True)
        subprocess.run(["git", "init", "-q"], cwd=into, check=True)
    apply(stack, into)
    return into
