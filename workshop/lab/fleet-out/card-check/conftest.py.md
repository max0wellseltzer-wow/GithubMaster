# Card for `conftest.py`

**No card for `conftest.py` turned up.** I had no Grep or directory listing, so I could not search every `.md` and `.json` file for the name. I opened the likely places one at a time:

- **Not there:** `CARDS.md`, `INDEX.md`, `CLAUDE.md`, `cards.json`, `.claude/cards.json`, `.claude/cards.md`, `.fractal/cards.json`, `graphify-out/cards.json`, `workshop/maps/CARDS.md`, `workshop/maps/README.md`, `workshop/maps/FILES.md`, `workshop/maps/INDEX.md`, `workshop/maps/cards.json`.
- **There, but they don't describe `conftest.py`:** `README.md`, `CONSTITUTION.md`, `.claude/preset.md`, `config/checks.txt`, `workshop/maps/PIECES.md` (lines 1–40 only).
- **The repo's own card index isn't a `.md` or `.json` file.** The fractal kit builds its cards "into graphify-out/fractal-cards.db" and never commits them (`loadout/kits/find/fractal/fractal.base/install.py:8-9`). That's outside what you asked me to search. Whether it has a `conftest.py` card: NOT CHECKED.
- **Only other mention I found:** a comment, not a card: "`pytest -q` from the repository root (conftest.py runs the script-style tests)" (`pyproject.toml:48`). The code agrees: script-style files become `ScriptFile` (`conftest.py:32-40`).

A search of the whole repo for `conftest` in `.md`/`.json` files: NOT CHECKED.

## The file's docstring against its code

With no card, the only description to check is the docstring at the top of the file.

| Claim | Code | Verdict |
|---|---|---|
| A file with "no `def test_` and no `class Test`" runs as one script (`conftest.py:5`) | The check is a text regex, `^\s*(?:async\s+)?def test_\|^class Test` (`conftest.py:20`). `def test_` can be indented or `async`. `class Test` only counts at column 0. Comments and strings count too. | Close, but less exact than the code |
| Runs in a fresh `python -I -B` from the repo root, passes on exit 0 (`conftest.py:6`) | `[sys.executable, "-I", "-B", path]` (`:94`), `cwd=ROOT` (`:64`), any non-zero exit fails (`:70-72`) | Correct |
| `config/checks.txt` gives one item per line (`conftest.py:7`) | Blank lines and `#` lines are skipped (`:52`). Each item is named `line{n}: {cmd}` (`:53`). | Correct |
| Templates, bench fixtures and archived code are not collected, per `pyproject.toml` (`conftest.py:8-9`) | `norecursedirs` lists `skeleton`, `fixtures`, `archived`, and also `.*`, `__pycache__`, `node_modules`, `scratch` (`pyproject.toml:52`) | Correct, but the list is incomplete |
| `GHM_SCRIPT_TEST_TIMEOUT`, default 600, limits one script or check (`conftest.py:11`) | `:21` sets it and `:65` applies it. A timeout fails with the last 4000 characters of stdout (`:69`). | Correct |

**A code problem the docstring doesn't mention:** `_run` sets `PYTHONIOENCODING=utf-8` for every command (`conftest.py:61`). But `-I` makes Python ignore `PYTHON*` environment variables, so script items (`:94`) never get that setting. Only the shell commands from `checks.txt` (`:81`) do. `PYTHONDONTWRITEBYTECODE` does nothing extra either, since `-B` already covers it.

## Proposed card

> `conftest.py` — Makes `pytest -q` at the repo root run every check: a test file with no `def test_`/`class Test` is run as a script (`python -I -B`, must exit 0, so it is never imported), and each command line in `config/checks.txt` is one test item; timeout `GHM_SCRIPT_TEST_TIMEOUT` (default 600 s). Symbols: `pytest_collect_file`, `pytest_pycollect_makemodule`, `ScriptFile`, `ScriptItem`, `ChecksFile`, `CheckItem`, `ScriptFailed`, `_run`, `_PYTEST_STYLE`, `_TIMEOUT`, `ROOT`.
