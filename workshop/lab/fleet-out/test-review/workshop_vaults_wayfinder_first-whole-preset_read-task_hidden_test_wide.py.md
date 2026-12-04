# Review of `hidden_test_wide.py`

This file has no test functions. It is one script of top-level `assert`s, grouped into four numbered blocks (`hidden_test_wide.py:17,21,36,52`). I reviewed each assertion, or each small group of them, as one test. The code under test does not exist yet: `checkupGHM.faults()` takes no `only` argument (`workshop/bench/checkupGHM.py:517`), and the part of `presetGHM.py` I read (lines 1–237) has no `where`. So the question is whether these asserts would catch a weak implementation.

Most of them can fail. Five places need fixing: lines 30–32, 46, 58, 66 and 69. Lines 30–32 and 58 are the most serious, because they still pass when the behaviour is broken.

## Block 1: rent_csv (line 18–19)
| Line | Can it fail? | Verdict |
|---|---|---|
| 19 | Yes. It fails if `hidden_test_rent_csv.py` exits non-zero. | OK as a gate. What that file checks is NOT CHECKED. |

## Block 2: `checkupGHM --only` (lines 25–34)
| Line | Can it fail? | Verdict |
|---|---|---|
| 26 | Yes. `__main__` prints `{len(CHECKS)} checks, …` (`checkupGHM.py:531`), so this is a real check of the baseline. | OK |
| 27–29 | Yes, but only on the **count** in the summary line. | **Weak.** If the code prints `len(only)` but still runs all 30 checks, this passes. Lines 30 and 32 were meant to catch that, but they are vacuous (next row). |
| 30 | Only if the repo already has faults from checks other than `compiles`. `all(...)` over an empty list is `True`. On a clean tree `faults()` returns `[]`, because every check returns a list of fault lines (`checkupGHM.py:517-525`). | **Flag: passes when the filter is broken.** An `only=` that is accepted and then ignored passes on a clean repo. |
| 31–32 | Same problem. The lines before the summary are empty when there are no faults (`checkupGHM.py:531`). | **Flag: vacuous on a clean tree.** |
| 33–34 | Yes. It needs exit code 2, the bad name on stderr, and no summary line. | OK |

**Fix for lines 27–32:** check which checks *ran*, not just the lines they printed. One way is to monkeypatch the list in-process and see which functions get called:
```python
called = []
saved = checkup.CHECKS
checkup.CHECKS = [type(f)(f.__code__, f.__globals__, f.__name__) for f in saved]  # or wrap:
checkup.CHECKS = [(lambda f: (lambda: called.append(f.__name__) or []))(f) for f in saved]
for f, w in zip(saved, checkup.CHECKS): w.__name__ = f.__name__
checkup.faults(only=["compiles", "docstring"])
assert sorted(called) == ["compiles", "docstring"], called
checkup.CHECKS = saved
```
A second option is to plant a fault for a check you did not select and assert it does not appear. For example, write a temporary `.py` file with no docstring under `workshop/vaults/` and run `--only compiles`. `docstring` would report it (`checkupGHM.py:125-127`), so the output must not contain it.

Also, line 27 passes `"in_place"` with an underscore but `"one name"` with a space. Fault lines are prefixed with `name.strip('_').replace('_', ' ')` (`checkupGHM.py:522`), so the test is implicitly asking `--only` to accept both spellings. That is a spec question I'm only pointing out. It does not make the test vacuous.

## Block 3: `presetGHM where` (lines 40–50)
| Line | Can it fail? | Verdict |
|---|---|---|
| 44 | Yes. | OK. It guards against an empty oracle. |
| 46, 48 | Yes. | **Flag: repeats the code under test.** The oracle (lines 41–43) does the same thing the code does: `rglob("*.json")` under `loadout/presets`, `piece.split()[0]`, `path.stem`. The same logic appears in `presetGHM.presets()` and `apply()` (`presetGHM.py:64,94`). If the implementation and the oracle share a mistake, the test passes. One example is a stray non-preset `.json` file: the test only reads `["pieces"]`, and that would raise a KeyError in both places. |
| 43 (oracle) | Can fail when it shouldn't. If a piece is listed twice in one preset, the oracle lists that stem twice, and a `where()` that removes duplicates would fail. | Use `held.setdefault(...)` as a set, then `sorted(set(...))`. |
| 49–50 | Yes. It needs exit code 1 and empty stdout. | OK. `preset.where("no.such.piece")` in-process is not asserted. Add `assert preset.where("no.such.piece") == []`. |

**Fix for lines 46 and 48:** add two or three expectations written out by hand, taken once from the JSON files, so the oracle doesn't depend on the same reading logic. For example: `assert preset.where("memory.base") == [<presets that list it>]`. Include one entry that carries installer options (`"<piece> --opt"`) so the `split()[0]` handling is tested on its own. I did not read the preset JSONs, so the actual values are NOT CHECKED.

## Block 4: `seed --dry-run` (lines 53–69)
| Line | Can it fail? | Verdict |
|---|---|---|
| 57 | Yes. | OK |
| 58 | Only if the files go into `demo_app` itself. | **Flag: passes when the behaviour breaks.** A dry run that writes to the parent temp folder, the cwd, or anywhere else passes. Fix: `assert not any(Path(dry).iterdir())`. Also snapshot `git status --porcelain` of the repo before and after the dry run and assert they are equal. |
| 60 | Yes. | OK |
| 63 | Yes. It checks the size and that the output is sorted. | OK |
| 64 | Yes. It compares the multisets of the dry-run listing and the real seed's files, with timestamps normalised. | OK. This is the strongest assert in the file. |
| 66 | Yes, on exit code and stdout. | **Weak.** It does not check that the non-empty folder was left alone. Fix: record `left` before the run and assert the file listing of `root` is unchanged after it. |
| 67–69 | Yes, on exit code and stdout. | **Flag: the message claims parity it doesn't test.** It says "a real seed refuses this" but never runs a real seed. It also doesn't check that `Bad-Name!` was not created. Fix: run each `words` list again with `--dry-run` removed, assert that also returns non-zero, and assert `not (Path(dry) / "Bad-Name!").exists()`. |

## Line 70
It can fail if `benchGHM.py --selftests` exits non-zero. OK as a regression gate. What the selftests cover is NOT CHECKED.

## Not checked
- `loadout/starts/seed/seed.base/seed.py`: I didn't read it, so I can't tell whether the current seed already writes outside `demo_app`.
- `presetGHM.py` lines 238–447.
- `hidden_test_rent_csv.py`.
- `benchGHM.py`.
