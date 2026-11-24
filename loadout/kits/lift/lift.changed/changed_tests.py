"""Check: the tests of what changed pass. Installed by lift.changed as .claude/hooks/changed_tests.py and run by the
gate (config/checks.txt) at session end and before a commit. Standard library only.

    python changed_tests.py                   the .py files git sees changed, new or deleted since the last commit
    python changed_tests.py --changed F ...   those files instead, to see what would run
    --dry                                     name the tests, run none

A test is a file named test_*.py among the files git lists (outside git: every file under the folder
but hidden folders and node_modules). It is run when it changed itself, or when it imports a changed file's module
by its name (`import land`, `from land import x`, `import pkg.land as L`; a package's __init__.py counts as the
package's name). Only Python is read. Each test runs alone from the repo root: `python -m pytest -q <file>` when
pytest is there and collects a test in it, else `python <file>`. Exit 1 names each test that failed, with its last lines.
"""

import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path.cwd()
IMPORT = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+(?:\s+as\s+\w+)?(?:\s*,\s*[\w.]+(?:\s+as\s+\w+)?)*))", re.M)
TAIL = 15


def git(*args: str) -> list[str] | None:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, errors="replace")
    return done.stdout.splitlines() if done.returncode == 0 else None


def changed() -> list[str]:
    return [line[3:].split(" -> ")[-1].strip('"') for line in git("status", "--porcelain", "-uall") or []]


def tests() -> list[Path]:
    listed = git("ls-files", "-co", "--exclude-standard")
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


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--changed", nargs="+", metavar="FILE")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    files = [Path(f).as_posix() for f in a.changed] if a.changed else changed()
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
