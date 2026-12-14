"""Check: the tests of what changed pass. Installed by lift.changed as .claude/hooks/changed_tests.py and run by the
gate (config/checks.txt) at session end (and before a commit only when gate.base --commits is installed too).
Standard library only.

    python changed_tests.py                   the files changed, new or deleted since the last commit, and the ones
                                              changed by commits not yet pushed (@{u}...HEAD, as the gate's Stop hook)
    python changed_tests.py --changed F ...   those files instead, to see what would run
    --dry                                     name the tests, run none

A test is a file named test_*.py among the files git lists (outside git: every file under the folder
but hidden folders and node_modules). It is run when it changed itself, or when it imports a changed file's module
by its name (`import land`, `from land import x`, `import pkg.land as L`, `from pkg import land, other`; a
package's __init__.py counts as the package's name). Only Python is read. The repo root is git's top folder, never
the current folder (outside git: the current folder). Paths come from git with -z, so non-ASCII names match. Each
test runs alone from the repo root: `python -m pytest -q <file>` when
pytest is there and collects a test in it, else `python <file>`. Exit 1 names each test that failed, with its last lines.
"""
from __future__ import annotations

import functools
import os
import re
import subprocess
import sys
import time
from pathlib import Path

FROM = re.compile(r"^\s*from\s+[\w.]+\s+import\s+(?:\(([^)]*)\)|([^\n#;]*))", re.M)
IMPORT = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+(?:\s+as\s+\w+)?(?:\s*,\s*[\w.]+(?:\s+as\s+\w+)?)*))", re.M)
TAIL = 15


def git(*args: str, where: Path | None = None) -> list[str] | None:
    """git's -z output split on NUL (no quoting), or None when git fails or is missing."""
    try:
        done = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=where or ROOT, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")
    except OSError:
        return None
    return [p for p in done.stdout.split("\0") if p] if done.returncode == 0 else None


def root() -> Path:
    found = git("rev-parse", "--show-toplevel", where=Path.cwd())
    return Path(found[0].strip()) if found else Path.cwd()


ROOT = root()


def changed() -> list[str]:
    """Uncommitted (staged, unstaged, deleted, untracked) plus what commits not yet pushed changed."""
    found = set(git("diff", "--name-only", "--no-renames", "-z", "HEAD") or git("diff", "--name-only", "-z", "--cached") or [])
    found |= set(git("ls-files", "-z", "-o", "--exclude-standard") or [])
    found |= set(git("diff", "--name-only", "--no-renames", "-z", "@{u}...HEAD") or [])
    return sorted(found)


@functools.cache                                          # asked twice a run (to choose, to count): one git call
def tests() -> list[Path]:
    listed = git("ls-files", "-z", "-co", "--exclude-standard")
    paths = [Path(p) for p in listed] if listed is not None else [
        p.relative_to(ROOT) for p in ROOT.rglob("*.py") if not any(part.startswith(".") or part == "node_modules"
                                                                   for part in p.relative_to(ROOT).parts)]
    return sorted(p for p in paths if p.suffix == ".py" and p.name.startswith("test_"))


def chosen(files: list[str]) -> list[Path]:
    names = {Path(f).parent.name if Path(f).name == "__init__.py" else Path(f).stem for f in files if f.endswith(".py")}
    picked = []
    for test in tests():
        try:
            text = (ROOT / test).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        said = {part for a, b in IMPORT.findall(text) for item in (a or b).split(",")
                for part in item.split(" as ")[0].strip().split(".")}
        said |= {item.split(" as ")[0].strip() for a, b in FROM.findall(text) for item in (a or b).replace("\n", ",").split(",")} - {""}
        if test.as_posix() in files or names & said:
            picked.append(test)
    return picked


def run(test: Path, pytest: bool) -> tuple[bool, str]:
    done = None
    if pytest:
        done = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(test)],
                              cwd=ROOT, capture_output=True, text=True, errors="replace")
        done = None if done.returncode == 5 else done        # 5: no test collected, so it is a script
    done = done or subprocess.run([sys.executable, "-B", str(test)], cwd=ROOT, capture_output=True, text=True, errors="replace")
    return done.returncode == 0, "\n".join((done.stdout + done.stderr).strip().splitlines()[-TAIL:])


def rel(name: str) -> str:
    """A name given on the command line, as a path from the repo root."""
    path = Path(os.path.realpath(name))
    try:
        return path.relative_to(os.path.realpath(ROOT)).as_posix()
    except ValueError:
        return Path(name).as_posix()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--changed", nargs="+", metavar="FILE")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    files = [rel(f) for f in a.changed] if a.changed else changed()
    picked = chosen(files)
    print(f"lift.changed: {len(files)} changed, {len(picked)} of {len(tests())} tests import them: "
          + (" ".join(p.as_posix() for p in picked) or "none"))
    if a.dry or not picked:
        sys.exit(0)
    has_pytest = subprocess.run([sys.executable, "-c", "import pytest"], capture_output=True).returncode == 0
    start, failed = time.time(), []
    for test in picked:
        ok, tail = run(test, has_pytest)
        failed += [] if ok else [f"FAILED {test.as_posix()}\n{tail}"]
    print("\n".join(failed) or f"all {len(picked)} passed", f"({time.time() - start:.1f} s)")
    sys.exit(1 if failed else 0)
