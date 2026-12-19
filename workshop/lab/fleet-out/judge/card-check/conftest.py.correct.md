I checked every path:line the file cites against the source, and I found no false claims.

## What I checked

**Search section**
- `loadout/kits/find/fractal/fractal.base/install.py:8-9` says the cards are rebuilt "into graphify-out/fractal-cards.db … and never committed". The file quotes this correctly.
- `pyproject.toml:48` says "`pytest -q` from the repository root (conftest.py runs the script-style tests)". The quote is exact.
- `conftest.py:32-40` shows that `pytest_pycollect_makemodule` returns `ScriptFile` when the regex doesn't match. Correct.
- `CARDS.md` does not exist, as the file says. `workshop/maps/PIECES.md:1-40` and `config/checks.txt` exist, and neither describes `conftest.py`. Correct.
- I did not open the rest of the "Not there" and "There" files (`INDEX.md`, `cards.json`, `.claude/*`, `README.md`, `CONSTITUTION.md`, and so on): NOT CHECKED.

**Docstring table**
- Line 1: the docstring at `:5` and the regex at `:20` match. The `re.M` flag makes `^class Test` count only at column 0, while `def test_` can be indented or `async`. Because it is a plain text regex, matches inside comments and strings count too. Correct.
- Line 2: `:6`, `:94` (`-I`, `-B`), `:64` (`cwd=ROOT`) and `:70-72` (any non-zero exit raises) all match. Correct.
- Line 3: `:7`, `:52` (skips blank and `#` lines) and `:53` (`name=f"line{n}: {cmd}"`) all match. Correct.
- Line 4: `:8-9` and `pyproject.toml:52` match, and the `norecursedirs` list is exactly as stated. Correct.
- Line 5: `:11`, `:21` (`"600"`), `:65` (`timeout=_TIMEOUT`) and `:69` (`out[-4000:]`) all match. Correct.

**The code problem it reports**
- `:61` sets `PYTHONIOENCODING`, `:94` uses `-I` and `:81` runs shell commands. All three lines are right.
- `-I` makes Python ignore `PYTHON*` environment variables. That comes from Python's own documented behaviour, not from any line in the repo. I think it is true, but no citation can back it.
- The remark that `PYTHONDONTWRITEBYTECODE` "does nothing extra" is true for script items. It is less clear for the `checks.txt` commands, though every Python command in `config/checks.txt:4-14` already passes `-B`, so it is effectively true there too.

**Proposed card**
- Every symbol it lists exists in `conftest.py`: `ROOT`, `_PYTEST_STYLE`, `_TIMEOUT`, `pytest_collect_file`, `pytest_pycollect_makemodule`, `ScriptFile`, `ChecksFile`, `ScriptFailed`, `_run`, `CheckItem`, `ScriptItem`.
- Its behaviour summary matches the code.

## False or unsupported claims

- **False:** none.
- **Unsupported (minor):** the claim that `-I` makes Python ignore `PYTHON*` variables rests on general Python knowledge, not on a cited line. It is still correct.
- **NOT CHECKED:** most of the files it lists as missing or as not describing `conftest.py`.

VERDICT: 5 keep
