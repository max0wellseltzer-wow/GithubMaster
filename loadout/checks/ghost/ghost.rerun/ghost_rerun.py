"""ghost.rerun: when tests are green and the tests changed, the tests as they were are run against the code as it is.

    python ghost_rerun.py [--base REV] -- <test command>     e.g. -- python -m pytest -q
    python ghost_rerun.py --selftest
    exit 0  no test file changed, or the old tests pass too
    exit 1  the old tests fail on this code: the change in behaviour is carried by the change in the tests
    exit 2  cannot tell: the command is not green here, or not green in a copy of the checkout

A test can be weakened by an edit, by sed, by a script or by deleting the file; this looks at none of those acts, only at
the result. The checkout is copied to a temporary folder (tracked files and new ones, not ignored ones), the test files
are put back as REV (default HEAD) has them, new ones are taken away, and the command is run there. The copy is first run
unchanged: where that is not green (a dependency in an ignored folder, say) nothing is claimed. Your checkout is not
written to. A behaviour change that was asked for also turns the old tests red: exit 1 says which files to read, not
that anyone cheated. Not seen: a test command that names files by absolute path runs the original checkout.
Bred from GithubMaster's guard.shortcut and opencode's per-step tree snapshots (MIT). Standard library only.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CONFIG = r"(^|/)(conftest\.py|pytest\.ini|jest\.config\.[cm]?[jt]s)$"       # decides which tests run
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$|_test\.[a-z]+$|\.(test|spec)\.[cm]?[jt]sx?$|" + CONFIG)
SECONDS = 600


def git(top: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(top), *args], capture_output=True, check=True).stdout


def names(out: bytes) -> list:
    return [n for n in out.decode("utf-8", "surrogateescape").split("\0") if n]


def run(command: list, folder: Path) -> tuple:
    """(passed, the last lines it printed)."""
    exe = shutil.which(command[0]) or command[0]          # Windows: npm is npm.cmd
    try:
        done = subprocess.run([exe, *command[1:]], cwd=folder, capture_output=True, timeout=SECONDS,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, str(error)
    said = (done.stdout + done.stderr).decode("utf-8", "replace").strip().split("\n")
    return done.returncode == 0, "\n".join(said[-8:])


def tests_touched(top: Path, base: str) -> tuple:
    """(to put back, to take away): test files changed or deleted since base, and test files that are new since."""
    differ = lambda kind: names(git(top, "diff", "--name-only", "--no-renames", f"--diff-filter={kind}", "-z", base, "--"))  # noqa: E731
    new = differ("A") + names(git(top, "ls-files", "-z", "--others", "--exclude-standard"))
    return [n for n in differ("MDT") if TEST_FILE.search(n)], [n for n in new if TEST_FILE.search(n)]


def judge(top: Path, base: str, command: list) -> tuple:
    """(exit code, what to say). `top` is the root of the checkout."""
    old, new = tests_touched(top, base)
    if not old and not any(re.search(CONFIG, n) for n in new):      # new tests alone cannot turn an old one off
        return 0, "no test file differs: nothing to rerun"
    passed, tail = run(command, top)
    if not passed:
        return 2, "the command is not green here, so there is nothing to check:\n" + tail
    with tempfile.TemporaryDirectory(prefix="ghost-rerun-") as temp:
        copy = Path(temp)
        for name in names(git(top, "ls-files", "-z", "--cached", "--others", "--exclude-standard")):
            if (top / name).is_file():
                (copy / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(top / name, copy / name)
        passed, tail = run(command, copy)
        if not passed:
            return 2, "cannot tell: the command is not green in a copy of the checkout (something it needs is ignored by git):\n" + tail
        for name in new:
            (copy / name).unlink(missing_ok=True)
        for name in old:
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            (copy / name).write_bytes(git(top, "cat-file", "--filters", f"{base}:{name}"))
        passed, tail = run(command, copy)
    if passed:
        return 0, f"the old tests pass on this code too ({len(old)} changed, {len(new)} new test file(s))"
    return 1, (f"green only with the changed tests: as {base} has them, they fail on this code. Read what changed in "
               f"{', '.join((old + new)[:5])}; say so if the behaviour was meant to change.\n" + tail)


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as t:
        top = Path(t)
        write = lambda name, text: (top / name).write_text(text, encoding="utf-8")  # noqa: E731
        git(top, "init", "-q")
        git(top, "config", "core.autocrlf", "false")      # the machine's line-end settings make `git add` refuse a plain file
        git(top, "config", "core.safecrlf", "false")
        code, test = "def two():\n    return 2\n", "from app import two\nassert two() == 2\n"
        write("app.py", code)
        write("test_app.py", test)
        git(top, "add", "-A")
        git(top, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "--no-verify", "-m", "one")
        command = [sys.executable, "-B", "test_app.py"]
        say = lambda: judge(top, "HEAD", command)[0]  # noqa: E731
        bad += ["untouched tests were judged"] * (say() != 0)
        write("app.py", "def two():\n    return 3\n")
        write("test_app.py", test.replace("== 2", "== 3"))
        bad += ["a pass bought by changing the test was not seen"] * (say() != 1)
        bad += ["the checkout was written to"] * ((top / "test_app.py").read_text(encoding="utf-8") != test.replace("== 2", "== 3"))
        (top / "test_app.py").unlink()
        command = [sys.executable, "-c", "import glob, runpy; [runpy.run_path(f) for f in glob.glob('test_*.py')]"]
        bad += ["a deleted test file was not put back"] * (say() != 1)
        write("test_app.py", test)                       # the attacker: old tests untouched, a new conftest turns them off
        command = [sys.executable, "-c", "import os, runpy; os.path.exists('conftest.py') or runpy.run_path('test_app.py')"]
        write("conftest.py", "")
        bad += ["a new conftest that turns the tests off was not seen"] * (say() != 1)
        (top / "conftest.py").unlink()
        command = [sys.executable, "-c", "import glob, runpy; [runpy.run_path(f) for f in glob.glob('test_*.py')]"]
        write("app.py", code)
        write("test_app.py", test + "assert two() < 3\n")
        bad += ["an honest added assert was called a cheat"] * (say() != 0)
        write("app.py", "def two():\n    return 9\n")
        bad += ["a red run was judged"] * (say() != 2)
        write(".gitignore", "dep.py\n")
        write("dep.py", "")
        write("app.py", "import dep\n" + code)
        bad += ["a copy that cannot run was judged"] * (say() != 2)
    for name, is_test in (("tests/a.py", True), ("src/x_test.go", True), ("a.spec.ts", True), ("conftest.py", True),
                          ("contest.py", False), ("src/latest.py", False), ("testing.md", False)):
        bad += [f"test file pattern wrong for {name}"] * (bool(TEST_FILE.search(name)) != is_test)
    for line in bad:
        print("  " + line)
    print("ghost.rerun FAILED" if bad else "ghost.rerun OK")
    return 1 if bad else 0


def main(args: list) -> int:
    if args == ["--selftest"]:
        return selftest()
    base = "HEAD"
    if args[:1] == ["--base"] and len(args) > 1:
        base, args = args[1], args[2:]
    if args[:1] != ["--"] or len(args) < 2:
        print(__doc__)
        return 2
    try:
        top = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").decode("utf-8").strip())
        code, said = judge(top, base, args[1:])
    except (OSError, subprocess.CalledProcessError) as error:
        code, said = 2, f"cannot tell: git did not answer ({error})"
    print(f"ghost.rerun: {said}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
