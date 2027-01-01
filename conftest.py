"""`pytest -q` from the repository root runs every test this repository has, of both kinds.

Most checks here are scripts: run by path, they print their findings and end with `sys.exit(1 if fails else 0)`.
Pytest cannot import such a file (the exit at import stops pytest itself, "INTERNALERROR ... SystemExit"), so a
test file with no `def test_` and no `class Test` is collected as one item that runs the script in a fresh
`python -I -B` from the repository root and passes on exit 0. Files with real pytest tests are collected the normal
way. The commands in config/checks.txt (the gate a commit and CI pass) are collected too, one item per line, so
`pytest -q` here means what "the checks pass" means. Templates, bench fixtures and archived code are not
collected (pyproject.toml, [tool.pytest.ini_options]). A file in a folder of NOT_TESTS is named like a test and is
none: it is collected as nothing, also when it is named on the command line.

GHM_SCRIPT_TEST_TIMEOUT (seconds, default 600) bounds one script or one check.

    python -B conftest.py --selftest     pytest takes no file of NOT_TESTS for a test, and still takes a script
"""
import os
import re
import subprocess
import sys

import pytest

# A test that imports a tool (benchGHM...) in-process would leave __pycache__ among the code (git-ignored, and no
# longer a checkup fault since 2026-12-13); every hook and script here already runs with -B. pytest's assertion
# rewriting honours it too.
sys.dont_write_bytecode = True

_PYTEST_STYLE = re.compile(r"^\s*(?:async\s+)?def test_|^class Test", re.M)
_TIMEOUT = int(os.environ.get("GHM_SCRIPT_TEST_TIMEOUT", "600"))
ROOT = os.path.dirname(os.path.abspath(__file__))
# Folders whose .py files are no tests, whatever their names. livecases: the case lists liveGHM.py loads with its own
# names handed in (S, LONGDIR). test_guide_starts.py there is named for its group (the test, guide and starts kits);
# run as a script it stopped at `S = globals()["S"]`, a red test of nothing (2026-12-26).
NOT_TESTS = ("workshop/bench/livecases",)


def _place(path):
    """A path as one spelling: links followed, and letter case folded where the system folds it (Windows)."""
    return os.path.normcase(os.path.realpath(str(path)))


def pytest_collect_file(parent, file_path):
    """config/checks.txt: one item per command line (comments and blank lines skipped)."""
    if os.path.normpath(str(file_path)) == os.path.join(ROOT, "config", "checks.txt"):
        return ChecksFile.from_parent(parent, path=file_path)
    return None


def pytest_pycollect_makemodule(module_path, parent):
    """Takes the place of pytest's Module for a script-style test file, so pytest never imports it."""
    if os.path.dirname(_place(module_path)) in [_place(os.path.join(ROOT, folder)) for folder in NOT_TESTS]:
        return NoTests.from_parent(parent, path=module_path)
    try:
        text = module_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if _PYTEST_STYLE.search(text):
        return None  # a real pytest file: pytest's own Module collects it
    return ScriptFile.from_parent(parent, path=module_path)


class ScriptFile(pytest.File):
    def collect(self):
        yield ScriptItem.from_parent(self, name="script")


class NoTests(pytest.File):
    """A file in a folder of NOT_TESTS: no item, so it is never run and never imported."""

    def collect(self):
        return []


class ChecksFile(pytest.File):
    def collect(self):
        for n, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            cmd = line.strip()
            if cmd and not cmd.startswith("#"):
                yield CheckItem.from_parent(self, name=f"line{n}: {cmd}", cmd=cmd)


class ScriptFailed(Exception):
    pass


def _run(args, shell=False):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    try:
        done = subprocess.run(
            args, shell=shell, cwd=ROOT, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=_TIMEOUT,
        )
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        raise ScriptFailed(f"timed out after {_TIMEOUT}s\n{out[-4000:]}") from None
    if done.returncode != 0:
        tail = (done.stdout[-4000:] + "\n" + done.stderr[-4000:]).strip()
        raise ScriptFailed(f"exit {done.returncode}\n{tail}")


class CheckItem(pytest.Item):
    def __init__(self, *, cmd, **kw):
        super().__init__(**kw)
        self.cmd = cmd

    def runtest(self):
        _run(self.cmd, shell=True)

    def repr_failure(self, excinfo):
        if isinstance(excinfo.value, ScriptFailed):
            return f"config/checks.txt `{self.cmd}`: {excinfo.value}"
        return super().repr_failure(excinfo)

    def reportinfo(self):
        return self.path, None, f"check {self.cmd}"


class ScriptItem(pytest.Item):
    def runtest(self):
        _run([sys.executable, "-I", "-B", str(self.path)])

    def repr_failure(self, excinfo):
        if isinstance(excinfo.value, ScriptFailed):
            return f"{os.path.relpath(self.path, ROOT)}: {excinfo.value}"
        return super().repr_failure(excinfo)

    def reportinfo(self):
        return self.path, None, f"script {self.path.name}"


def selftest() -> int:
    """pytest, asked for the case lists by folder and by file, collects nothing from them; asked for a script-style
    test file it still collects one item (the control: the rule did not swallow every script)."""
    def collected(path):
        done = subprocess.run([sys.executable, "-B", "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", path],
                              cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=_TIMEOUT)
        return [line for line in done.stdout.splitlines() if "::" in line], done.returncode

    bad = []
    for path in ("workshop/bench/livecases", "workshop/bench/livecases/test_guide_starts.py"):
        items, code = collected(path)
        if items or code != 5:               # 5 is pytest's "no tests collected"
            bad.append(f"{path}: pytest collected {items or 'nothing'} and exited {code}; wanted nothing and exit 5")
    control = "loadout/checks/conflict/conflict.markers/test_conflict_markers.py"
    items, code = collected(control)
    if items != [control + "::script"] or code != 0:
        bad.append(f"{control}: pytest collected {items} and exited {code}; wanted its one script item and exit 0")
    print("\n".join(bad + ["CONFTEST FAILED" if bad else "CONFTEST OK"]))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] != ["--selftest"]:
        print(__doc__)
        sys.exit(2)
    sys.exit(selftest())
