## What would break if the proposals were applied

**Nothing.** The file proposes exactly one change: the card text at `workshop/lab/fleet-out/card-check/conftest.py.md:28`. It suggests no edits to `conftest.py`, `pyproject.toml` or `config/checks.txt`, so no code path changes and no caller can break.

### The card against the code it describes
If someone used the card to find or call things, these are the points that matter:

- **All 11 symbols in the card exist under those exact names:** `_PYTEST_STYLE` `conftest.py:20`, `_TIMEOUT` `:21`, `ROOT` `:22`, `pytest_collect_file` `:25`, `pytest_pycollect_makemodule` `:32`, `ScriptFile` `:43`, `ChecksFile` `:48`, `ScriptFailed` `:56`, `_run` `:60`, `CheckItem` `:75`, `ScriptItem` `:92`. None is missing and none is extra, so a reader using the card to find a symbol won't hit a dead name.
- **Script files are never imported:** correct. `pytest_pycollect_makemodule` returns a `ScriptFile` in place of pytest's Module (`conftest.py:33,40`).
- **Scripts run as `python -I -B` and must exit 0:** `conftest.py:94`, `:70-72`.
- **Each line of `config/checks.txt` is one item:** `conftest.py:27-28`, `:50-53`.
- **Timeout:** `GHM_SCRIPT_TEST_TIMEOUT` with a default of 600 (`conftest.py:21`), applied at `:65`.
- **Small inaccuracy:** the card says "no `def test_`/`class Test`". The real test is the regex at `conftest.py:20`, which matches `class Test` only at column 0, matches indented or `async` `def test_`, and also matches inside comments and strings. The report's table already says this (`conftest.py.md:18`). Even so, the error is only in the documentation and breaks nothing.

### Side findings in the report
- **The `PYTHONIOENCODING` / `-I` point** (`conftest.py.md:24`) is an observation, not a proposed change. `_run` sets the variable (`conftest.py:61`), and script items run with `-I` (`:94`). Since `-I` implies `-E`, the child ignores `PYTHON*` variables, so the observation holds. I would not expect a failure from it: the parent decodes output with `errors="replace"` (`:65`), so the worst case is garbled characters in a failure message. If a future fix removed `-I` to address this, scripts would start seeing the user's environment and site-packages. That would be a real behaviour change, but the report doesn't propose it.
- **Citations:** `pyproject.toml:48` and `:52` match what the report quotes.

### Gaps
- **No destination for the card.** The report doesn't say where it would go. It points to `graphify-out/fractal-cards.db` as the real card store. Whether writing a card there has any consumers that could be affected: NOT CHECKED.
- **`python_files` / `testpaths`:** whether these are set anywhere other than the ini block I read (`pyproject.toml:51-52`) was NOT CHECKED. It wouldn't change the verdict.

VERDICT: 4 keep
