# Review of `workshop/lab/fleet-out/card-check/conftest.py.md`: can a maintainer act on it today?

Partly. The facts hold up. I checked every citation against `conftest.py:1-103` and `pyproject.toml:48-52`, and each line says what the report claims. But the report doesn't say what to do with most of what it found.

## What a maintainer can use as-is
- **The docstring table.** Every row is backed by a correct line cite: the regex at `conftest.py:20`, `-I -B` at `:94`, `cwd=ROOT` at `:64`, the skip rule at `:52`, item names at `:53`, the timeout at `:21` and `:65`, and the 4000-character tail at `:69`.
- **The `PYTHONIOENCODING` finding.** It's real and specific. `_run` sets it at `conftest.py:61`, and script items run with `-I` at `:94`, which tells Python to ignore `PYTHON*` variables.
- **The proposed card.** It can be pasted in as written, and its list of symbols matches the file.

## Vague
- **Where the card goes.** The report never says which file or store should hold it. It says no card index was found and that the real one is a `.db` file it didn't check. So the maintainer is left with a card and nowhere to put it.
- **"Close, but less exact than the code" (row 1).** There's no suggested docstring wording. The proposed card then repeats the same loose phrase ("no `def test_`/`class Test`"), which is the imprecision the report itself pointed out.
- **"Correct, but the list is incomplete" (row 4).** It doesn't say whether the docstring should list `.*`, `node_modules` and `scratch`, or whether leaving them out is fine.
- **"`PYTHONDONTWRITEBYTECODE` does nothing extra either."** This is only true for script items. The shell commands from `checks.txt` (`conftest.py:81`) don't get `-B`, so for them the variable does matter. As written, it reads like a hint to delete the variable, and that would be wrong.

## Missing
- **A fix for the `-I` / `PYTHONIOENCODING` problem.** The report doesn't propose one, such as adding `-X utf8` to the argument list at `:94`. It also doesn't say whether the problem shows up in practice, for example scripts that print non-ASCII on Windows.
- **The timeout path drops stderr.** Line `:69` shows stdout only, while a normal failure at `:71` shows both stdout and stderr. The report cites `:69` but doesn't call out this gap.
- **The read-failure fallback.** If the file can't be read (`OSError`), `conftest.py:36-37` returns `None`, so pytest falls back to importing the file normally. That is the exact crash the docstring warns about at `:4`. The report doesn't mention it.
- **No priority.** Nothing says which item matters most: the card, the docstring wording or the code bug.

## Padded
- **The list of places it searched (line 5, 13 paths).** This is how the agent searched, not something to act on. One line saying "no card found in the usual index files; full search NOT CHECKED" would do.
- **Repeated "NOT CHECKED" notes about search coverage (lines 3, 7 and 10).** These say the same thing three times.
- **"The code agrees" (line 8).** This restates the docstring and adds nothing.

VERDICT: 3 fix
