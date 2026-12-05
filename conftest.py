"""`pytest -q` from the repository root runs every test this repository has, of both kinds.

Most checks here are scripts: run by path, they print their findings and end with `sys.exit(1 if fails else 0)`.
Pytest cannot import such a file (the exit at import stops pytest itself, "INTERNALERROR ... SystemExit"), so a
test file with no `def test_` and no `class Test` is collected as one item that runs the script in a fresh
`python -I -B` from the repository root and passes on exit 0. Files with real pytest tests are collected the normal
way. The commands in config/checks.txt (the gate a commit and CI pass) are collected too, one item per line, so
`pytest -q` here means what "the checks pass" means. Templates, bench fixtures and archived code are not
collected (pyproject.toml, [tool.pytest.ini_options]).

GHM_SCRIPT_TEST_TIMEOUT (seconds, default 600) bounds one script or one check.
"""
import os
import re
import subprocess
import sys

import pytest

# A test that imports a tool (benchGHM...) in-process would leave __pycache__ among the code, which the checkup
# then reports as a fault ("a cache folder among the code"); every hook and script here already runs with -B.
# pytest's assertion rewriting honours it too.
sys.dont_write_bytecode = True

_PYTEST_STYLE = re.compile(r"^\s*(?:async\s+)?def test_|^class Test", re.M)
_TIMEOUT = int(os.environ.get("GHM_SCRIPT_TEST_TIMEOUT", "600"))
ROOT = os.path.dirname(os.path.abspath(__file__))


def pytest_collect_file(parent, file_path):
    """config/checks.txt: one item per command line (comments and blank lines skipped)."""
    if os.path.normpath(str(file_path)) == os.path.join(ROOT, "config", "checks.txt"):
        return ChecksFile.from_parent(parent, path=file_path)
    return None


def pytest_pycollect_makemodule(module_path, parent):
    """Takes the place of pytest's Module for a script-style test file, so pytest never imports it."""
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
