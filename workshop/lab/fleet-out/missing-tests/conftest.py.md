# conftest.py: is there a test for it?

**No test found, but my search was incomplete.** I only had a file-read tool. I couldn't grep and couldn't list folders, so I could not search every `test_*.py` for imports of `conftest`. The search for those imports is **NOT CHECKED**. I tried these paths and none of them exist: `test_conftest.py`, `tests/conftest.py`, `tests/test_conftest.py`, `tests/`, `workshop/tests`, `loadout/tests`, `workshop/build/test_makeGHM.py`, `workshop/bench/test_benchGHM.py`, `loadout/test_settings_merge.py`, `loadout/checks/dupes/dupes.clones/test_dupes_check.py`, `loadout/checks/rebuild/rebuild.island/test_island_check.py`.

I also didn't find any existing pytest file to copy the style from (**NOT CHECKED**). The file below follows the repository's habits instead: standard library plus pytest only, and it runs things by their path in a subprocess.

## What conftest.py does
- **Script-style files:** a file with no `def test_` and no top-level `class Test` (pattern at `conftest.py:20`) is never imported. It becomes one item named `script` (`conftest.py:32-45`). That item runs `python -I -B <file>` from the repository root (`conftest.py:94`, `cwd=ROOT` at `:64`) and fails if the exit code isn't 0 (`:70-72`).
- **Checks file:** `config/checks.txt` gives one item per command line, skipping blank lines and `#` comments (`:25-29`, `:48-53`). Each item is named `line{n}: {cmd}` and runs in a shell (`:81`).
- **Timeout:** `GHM_SCRIPT_TEST_TIMEOUT` sets the timeout, default 600 seconds (`:21`). A timeout counts as a failure (`:67-69`).
- **Failure messages:** they name the file's path relative to the root, or the command from checks.txt (`:83-86`, `:96-99`).

## Proposed file: `test_conftest.py` (repository root)

It copies `conftest.py` into a temporary folder and runs a separate pytest there, so the real repository's checks never run. It uses no network and no tokens.

```python
"""conftest.py at the repository root: script-style files run as one item, config/checks.txt runs one item per line.

Each test copies conftest.py into a fresh folder outside the repository and runs a child pytest there, so the
repository's own scripts and checks never run. No network, no tokens.
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import textwrap

import pytest

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFTEST = os.path.join(ROOT, "conftest.py")


def _load_conftest():
    spec = importlib.util.spec_from_file_location("ghm_root_conftest_under_test", CONFTEST)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_tree(tmp_path, files):
    shutil.copy(CONFTEST, tmp_path / "conftest.py")
    (tmp_path / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")  # pins rootdir to tmp_path
    for rel, body in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(body), encoding="utf-8")


def _pytest(tmp_path, *args, timeout=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if timeout is not None:
        env["GHM_SCRIPT_TEST_TIMEOUT"] = str(timeout)
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-rA", *args],
        cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )


# --- the pattern that tells a pytest file from a script -------------------------------------------------------

@pytest.mark.parametrize("text, is_pytest", [
    ("def test_x():\n    pass\n", True),
    ("async def test_x():\n    pass\n", True),
    ("class Foo:\n    def test_x(self):\n        pass\n", True),   # indented def still counts
    ("class TestThing:\n    pass\n", True),
    ("    class TestNested:\n        pass\n", False),             # only a top-level class Test counts
    ("import sys\nsys.exit(0)\n", False),
    ("def helper():\n    pass\n# def test_ in a comment, not at line start\n", False),
])
def test_pytest_style_pattern(text, is_pytest):
    mod = _load_conftest()
    assert bool(mod._PYTEST_STYLE.search(text)) is is_pytest


def test_default_timeout_is_600(monkeypatch):
    monkeypatch.delenv("GHM_SCRIPT_TEST_TIMEOUT", raising=False)
    assert _load_conftest()._TIMEOUT == 600


# --- collection ---------------------------------------------------------------------------------------------------

def test_collects_scripts_as_one_item_and_pytest_files_normally(tmp_path):
    _make_tree(tmp_path, {
        "test_script.py": "import sys\nsys.exit(0)\n",
        "test_real.py": "def test_a():\n    pass\n\ndef test_b():\n    pass\n",
    })
    done = _pytest(tmp_path, "--collect-only", "-q")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "test_script.py::script" in done.stdout
    assert "test_real.py::test_a" in done.stdout
    assert "test_real.py::test_b" in done.stdout
    assert "INTERNALERROR" not in done.stdout + done.stderr  # the script's sys.exit was never imported


def test_checks_txt_one_item_per_command_line(tmp_path):
    _make_tree(tmp_path, {
        "config/checks.txt": "# a comment\n\nexit 0\n   \n# another\nexit 0\n",
    })
    done = _pytest(tmp_path, "--collect-only", "-q", "config/checks.txt")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "line3: exit 0" in done.stdout
    assert "line6: exit 0" in done.stdout
    assert "line1" not in done.stdout and "line2" not in done.stdout


def test_other_txt_files_are_not_collected(tmp_path):
    _make_tree(tmp_path, {"config/other.txt": "exit 1\n", "test_ok.py": "pass\n"})
    done = _pytest(tmp_path, "--collect-only", "-q", "config/other.txt")
    assert "other.txt::" not in done.stdout


# --- running ------------------------------------------------------------------------------------------------------

def test_script_exit_codes_decide_pass_and_fail(tmp_path):
    _make_tree(tmp_path, {
        "test_ok.py": "import sys\nprint('fine')\nsys.exit(0)\n",
        "test_bad.py": "import sys\nprint('BROKEN-MARKER')\nsys.exit(1)\n",
    })
    done = _pytest(tmp_path)
    out = done.stdout + done.stderr
    assert done.returncode == 1, out
    assert "PASSED test_ok.py::script" in out
    assert "FAILED test_bad.py::script" in out
    assert "test_bad.py: exit 1" in out      # repr_failure names the path relative to root
    assert "BROKEN-MARKER" in out            # and carries the script's output tail


def test_script_runs_isolated_from_root(tmp_path):
    _make_tree(tmp_path, {
        "sub/test_where.py": """\
            import os, sys
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            ok = (os.getcwd() == root and sys.flags.isolated == 1 and sys.dont_write_bytecode
                  and os.environ.get("PYTHONIOENCODING") == "utf-8")
            print(os.getcwd(), sys.flags.isolated, sys.dont_write_bytecode, os.environ.get("PYTHONIOENCODING"))
            sys.exit(0 if ok else 1)
            """,
    })
    done = _pytest(tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "PASSED sub/test_where.py::script" in done.stdout


def test_checks_txt_commands_run_in_a_shell_from_root(tmp_path):
    py = f'"{sys.executable}"'
    _make_tree(tmp_path, {
        "config/checks.txt": (
            f"{py} -c \"import os,sys; sys.exit(0 if os.path.isfile('pytest.ini') else 1)\"\n"
            f"{py} -c \"import sys; print('CHECK-FAILED-MARKER'); sys.exit(3)\"\n"
        ),
    })
    done = _pytest(tmp_path, "config/checks.txt")
    out = done.stdout + done.stderr
    assert done.returncode == 1, out
    assert out.count("PASSED config/checks.txt::line1") == 1
    assert "FAILED config/checks.txt::line2" in out
    assert "exit 3" in out and "CHECK-FAILED-MARKER" in out
    assert "config/checks.txt `" in out      # CheckItem.repr_failure names the command


def test_timeout_fails_the_item(tmp_path):
    _make_tree(tmp_path, {"test_slow.py": "import time\nprint('started')\ntime.sleep(5)\n"})
    done = _pytest(tmp_path, timeout=1)
    out = done.stdout + done.stderr
    assert done.returncode == 1, out
    assert "FAILED test_slow.py::script" in out
    assert "timed out after 1s" in out
```

## Status
- **The test was NOT RUN.** I can't run commands, so it has not been executed.
- **Assumptions to verify when you run it:**
  - The file goes at the repository root. Nothing in `pyproject.toml:52`'s `norecursedirs` excludes that location.
  - The child pytest prints `PASSED <nodeid>` and `FAILED <nodeid>` lines because of `-rA`.
  - In `test_checks_txt_commands_run_in_a_shell_from_root`, the quoting of `sys.executable` works with `shell=True` on POSIX. On Windows `cmd`, the inner single quotes are fine, but I haven't checked that.
