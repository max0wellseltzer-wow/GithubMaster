# Review of `hidden_test_long.py`

**Summary:** Every part can fail, and none of them asserts a mock. Three things need fixing:
- Two checks in `checkup_only` are empty: they pass even when `--only` does nothing.
- The refusal checks in `seed_dry_run` also pass when the program crashes.
- The whole run can stop before it prints its `CHECKS` line.

`rent_csv`, `preset_where`, `selftests` and `cold_rewrites` are real.

Context: in this checkout the new behaviour does not exist yet. `faults()` takes no arguments (`workshop/bench/checkupGHM.py:517`), and presetGHM's `__main__` has no `where` branch (`loadout/presets/presetGHM.py:414-446`). So I judged each test against what it would accept, not against a working version.

## `rent_csv` (lines 24-27)
**Can it fail?** Yes, on a non-zero exit (line 27). It only hands the work to `hidden_test_rent_csv.py`, and that file is not in this checkout (reading it failed: "File does not exist"). How strong this part is: **NOT CHECKED**. If that file is missing from the copy, this part always fails, so it is never empty.

## `checkup_only` (lines 30-44): **flagged**
Parts that are real:
- **Line 36** pins `len(checkup.CHECKS)` against the summary line that `checkupGHM.py:531` prints.
- **Line 44** checks exit 2, the bad name in stderr, and no summary line.

Problems:
1. **Line 40 is empty.** `all(line.startswith("compiles") for line in checkup.faults(only=["compiles"]))` is True on an empty list. `compiles()` only reports files that don't parse (`checkupGHM.py:87-95`), and a repo that runs normally has none. So the result is `[]`, and the line passes even if `only=` filters nothing out.
2. **Line 42 is empty in the same way.** `ran` holds the fault lines from `--only docstring`. If every file has a docstring, `ran == []` and the check passes. It only works by luck: when the copy happens to have faults from *other* checks (for example `backup`, "there is no remote", `checkupGHM.py:333`) and `--only` fails to filter them out.
3. **Lines 37-39 check counts only, so they pass when the code under test is broken.**
   - An implementation that prints `f"{len(only)} checks, ..."` but still runs all 30 checks passes.
   - The docstring promises "in the file's order" (line 31), and nothing tests that. `["docstring", "compiles"]` only checks that the count is 2.

**Change that makes it real:** call it in-process with stand-in checks whose output you know. The thing under test is the filtering, so stubbing the checks themselves is fine:
```python
saved = checkup.CHECKS
def mk(n): f = lambda: [f"fault-{n}"]; f.__name__ = n; return f
checkup.CHECKS = [mk("compiles"), mk("docstring"), mk("in_place"), mk("map_")]
try:
    got = checkup.faults(only=["map", "compiles"])
    assert [l.split()[0] for l in got] == ["compiles", "map"], got   # filtered AND in file order
    assert checkup.faults(only=["in place"]) == [f"{'in place':11} fault-in_place"]
finally:
    checkup.CHECKS = saved
```
For the CLI, also check that the lines before the summary name only the checks you asked for. A missing fault proves nothing, so put one in on purpose first: write a temporary `.py` with no docstring under `workshop/vaults/`, run `--only compiles`, and assert that `docstring` does **not** appear. Then run `--only docstring` and assert that it **does**. Delete the file in a `finally`.

## `preset_where` (lines 47-62)
**Can it fail?** Yes. The expected answer comes from the JSON files, not from `where()` itself. The check runs over every piece both in-process (line 58) and through the CLI (line 60), and also checks the "no such piece" path (line 62).

Weaknesses:
- Lines 53-55 rebuild the lookup itself (`rglob("*.json")`, `piece.split()[0]`, `path.stem`), which is the same logic as `presetGHM.presets`/`apply` (`presetGHM.py:64,94`). So it partly repeats the code under test. That is acceptable, because the data comes from outside the code.
- If one preset lists a piece twice, `names` holds that preset's name twice. Then a correct de-duplicating `where` fails. **Fix:** `held.setdefault(...)` into a `set`, then compare with `sorted(set_)`.
- Whether any piece name is a prefix of another (which would catch a substring-match bug) is **NOT CHECKED**. To be sure, add an assert that some piece in a preset has options. `plugins.on --on caveman@githubmaster` is one, per `presetGHM.py:393`.

Not flagged.

## `seed_dry_run` (lines 65-83): **flagged (refusals)**
Parts that are real:
- **Line 72:** nothing is written.
- **Line 77:** more than 20 files, and the output is sorted.
- **Line 78:** the dry-run list exactly equals the files a real seed leaves, with timestamps normalised.

Problem: **lines 80 and 83 pass on a crash.** Each only asserts `returncode != 0 and not stdout`. A traceback exits 1 with output on stderr, so a dry-run branch that raises (say, on a missing `--purpose`) counts as a "refusal". The real refusals are `parser.error` calls, which exit 2 with a message:
- `seed.py:944`: "is not empty"
- `seed.py:952`: "--purpose is required"
- `seed.py:955`: "must match"

**Fix:**
```python
assert done.returncode == 2 and "is not empty" in done.stderr and "Traceback" not in done.stderr
# line 83, per case:
for words, said in (([...,"--dry-run"], "--purpose is required"), ([... "Bad-Name!" ...], "must match")):
    done = run(SEED, *words)
    assert done.returncode == 2 and said in done.stderr and not done.stdout.strip()
```

## `selftests` (lines 86-88)
**Can it fail?** Yes. `--selftests` is a real mode (`workshop/bench/benchGHM.py:6`). It only checks the exit code, which is the right signal for "keep them passing". Whether benchGHM exits non-zero when one piece's selftest fails: **NOT CHECKED**, because I did not read its `--selftests` code. Not flagged.

## `cold_rewrites` (lines 91-102)
**Can it fail?** Yes, and the inputs tell wrong implementations apart:
- Line 98: two rows have cold > 0, while the cold values sum to 3. So "number of rows" and "sum of cold" give different answers.
- Line 101 (`{"rewritten": 7}` gives `(0, 7)`) pins that rewritten is summed over *all* rows.
- Lines 100-101 cover missing keys.
- Line 102 runs the real selftest (`usageGHM.py:7`).

Not flagged.

## Harness (lines 107-116): **flagged**
`except Exception` does not catch `SystemExit`. The code under test raises `SystemExit` for normal refusals, for example `presetGHM.presets()` and `preset_path()` (`presetGHM.py:59,67`). If an in-process call does that (`preset.where` at line 58, or `checkup.faults` at line 40), the script exits early with no `CHECKS n/m` line. Then `grade_checks` gets no count. **Fix:** `except (Exception, SystemExit) as error:`.
