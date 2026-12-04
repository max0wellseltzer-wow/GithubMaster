No high-severity problems found. There is no `eval`/`exec`, no deserialisation, no file writes and no hard-coded secrets in `conftest.py`. The file does run code on purpose: shell commands from `config/checks.txt` and every script-style test file. The findings below are about how far that reaches and what ends up in logs.

## Findings

### 1. `shell=True` on lines from `config/checks.txt`: Low (by design)
- **Where:** `conftest.py:81` calls `_run(self.cmd, shell=True)`, and `_run` passes it on at `conftest.py:63-64`.
- **How it is reached:** `pytest_collect_file` matches `<ROOT>/config/checks.txt` (`conftest.py:27-28`). `ChecksFile.collect` turns each non-blank line that is not a comment into a `CheckItem` (`conftest.py:50-53`), and each one runs through `/bin/sh` (or `cmd.exe` on Windows) with `cwd=ROOT`.
- **Risk:** Whoever can edit `checks.txt` can run any shell command on any machine that runs `pytest -q`, including CI. The file's own comment says "Only Max changes this file. Sessions cannot edit it." (`config/checks.txt:2`). That is a policy statement; I could not see it enforced in what I read (NOT CHECKED: CODEOWNERS, branch protection, hooks). No outside input reaches the command, so this is not injection. The trust boundary is the repository itself.
- **Fix (optional hardening):** None of the current lines (`config/checks.txt:4-14`) use pipes, redirects, globs or `&&`. That means `_run(shlex.split(self.cmd), shell=False)` would work for all of them and remove the shell layer. Protect `config/checks.txt` with CODEOWNERS or branch protection.

### 2. `python` in checks is found through PATH, not `sys.executable`: Low
- **Where:** `config/checks.txt:4,6,8,13,14` start with bare `python`. They run through the shell at `conftest.py:81`.
- **Risk:** A writable directory early in PATH, or a `python` on PATH that is not the interpreter running pytest, will run instead. Script tests are not affected because they use `sys.executable` (`conftest.py:94`).
- **Fix:** In `CheckItem.runtest`, replace a leading `python` token with `sys.executable`. Alternatively, put the venv's bin directory at the front of PATH in the `env` built at `conftest.py:61`.

### 3. Full environment passed to child processes, and their output copied into failure reports: Low
- **Where:** `conftest.py:61` copies all of `os.environ` into the child's environment. On failure, `conftest.py:68-69` and `conftest.py:71-72` put the last 4000 characters of stdout/stderr into the exception message. That message is shown by `repr_failure` (`conftest.py:85`, `conftest.py:98`).
- **Risk:** Any token in the environment (for example a GitHub token in CI) is visible to every script and check. If a script prints it, it lands in the pytest failure output and the CI logs. `conftest.py` itself never logs secrets. The leak only happens if a child process prints one (NOT CHECKED across the child scripts).
- **Fix:** Pass a reduced environment containing only the variables the children need, such as PATH, HOME, SYSTEMROOT and the `GHM_*` variables. Or redact known secret variable names from `tail` before raising.

### 4. Every test file without `def test_` is run as a script: Informational
- **Where:** `conftest.py:32-40` and `conftest.py:94`.
- **How it is reached:** Any file matching pytest's default `python_files` (`test_*.py` / `*_test.py`; `pyproject.toml:51-52` does not override it) that has no `def test_` or `class Test` gets run in full. That happens even if it was not written as a test. Files given explicitly on the pytest command line are also run.
- **Risk:** Collecting tests now means running code with all the side effects of whatever the script does, while pytest normally only imports test modules. `-I` (`conftest.py:94`) ignores `PYTHON*` variables and user site-packages, which is good. However, `cwd=ROOT` means a script that writes relative paths writes into the repository. NOT CHECKED: whether any collected script writes outside the workspace.
- **Fix:** Optionally require an explicit marker (for example a `# ghm: script-test` header) instead of relying on the absence of `def test_`.

### 5. `GHM_SCRIPT_TEST_TIMEOUT` is not validated: Very low
- **Where:** `conftest.py:21`.
- **Risk:** A value that is not a number stops pytest at import time with a `ValueError`. A value of `0` or below makes every item time out at once. This only affects availability and is set by whoever controls the environment.
- **Fix:** Wrap the conversion in try/except and require a positive value.

## What I checked and found clean
- **eval/exec/unsafe deserialisation:** None. The only imports are `os`, `re`, `subprocess`, `sys` and `pytest` (`conftest.py:13-18`). There is no `pickle`, `yaml`, `marshal`, `eval` or `exec`.
- **Shell injection from outside input:** The only `shell=True` call (`conftest.py:81`) gets its commands from a file in the repository. No CLI argument, environment variable or network input is added to a command. Script items use an argument list with `shell=False` (`conftest.py:94`, default at `conftest.py:60`).
- **Path traversal:** Paths come from pytest's collector, which is limited by `norecursedirs` (`pyproject.toml:52`). The `checks.txt` match uses `normpath` against a fixed absolute path (`conftest.py:27`). `relpath` at `conftest.py:98` is only used for display.
- **File writes:** `conftest.py` writes nothing. It only reads (`conftest.py:35`, `conftest.py:50`). `-B` and `PYTHONDONTWRITEBYTECODE=1` (`conftest.py:61`, `conftest.py:94`) stop child processes from writing `.pyc` files.
- **Secrets in code:** None in `conftest.py`, `config/checks.txt` or `pyproject.toml`.
- **NOT CHECKED:** what the scripts listed in `checks.txt` (`dupes_check.py`, `island_check.py`, `benchGHM.py`, `makeGHM.py`, `lookGHM.py`) and the script-style test files do once they are running.
