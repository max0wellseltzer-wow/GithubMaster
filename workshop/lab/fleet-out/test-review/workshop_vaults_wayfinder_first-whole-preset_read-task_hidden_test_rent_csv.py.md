I couldn't find `rent`, `rent_csv`, `rent_selftest` or `exam_selftest` in `workshop/bench/benchGHM.py`. The file is too large to read in one go and I couldn't search it. So I judged every check below only from what the test file shows. How those functions behave is **NOT CHECKED**.

The file has no test functions. It is one script of top-level `assert`s (`hidden_test_rent_csv.py:20-35`), so I reviewed each assert.

## One problem for the whole file
- Its docstring says "Exit 0 when rent_csv does what was asked" (`:1`), and it grades with bare `assert`. If the grader runs it with `python -O`, Python skips every assert, and the script prints "rent_csv ok" and exits 0 whatever `rent_csv` does. How the grader runs it is NOT CHECKED. **Fix:** replace `assert` with a `check(cond, msg)` helper that calls `sys.exit(1)`, or have the grader run it without `-O`.

## Each assertion

| Line | What it checks | Can it fail? | Problem |
|---|---|---|---|
| `:20` | The header matches exactly | Yes | None. It's real. |
| `:22` | Row `a`, cost +0.200 (0.7 − 0.5) | Yes | None. The values are fixed numbers. |
| `:23` | Row `b`, cost −0.100 | Yes | Partly. The input row is `right="WRONG"` (`:17`), yet the test expects it counted like any other run. If the spec says wrong answers should be left out or marked, this check locks in the opposite. It's one row that proves nothing about how verdicts are handled. **Fix:** add a case where only the verdict differs and assert the specified outcome, for example that the row is excluded or flagged. |
| `:24` | Whole preset against bare, +0.400 | Yes | None. It's real. |
| `:25` | Phase 2 gets its own question label, −0.100 | Yes | None. It's real. |
| `:26` | `len(body) == len(bench.rent(rows)) - 2` | Only against `rent()` | **Flagged: it uses the code under test as its answer key.** If `rent` and `rent_csv` share a helper that drops or duplicates rows, both break together and this still passes. It also assumes `rent()` prints exactly 2 header lines. Each of `:22-25` uses `in`, so extra rows (including duplicates) are only caught through this line. **Fix:** `assert len(body) == 4, body`. The fixture in `:17-18` gives exactly four comparisons: a, b and whole-vs-bare in the base phase, plus a in phase 2. Phase 2 has no bare run, so it has no whole-preset row. |
| `:27` | Row order equals `rent()`'s order | Only against `rent()` | **Flagged: same issue.** If `rent_csv` is built from `rent()`, or both share an ordering step, this passes whether the order is right or wrong. It also depends on `rent()`'s text layout (`split("\|")[1]`). **Fix:** write out the expected order, for example `assert [r[0] for r in body] == ["(whole preset, against bare)", "a", "b", "a"]`. Use whatever order the spec actually gives; I didn't check it. |
| `:28-29` | Uneven run counts give `["2","1"]` | Yes | Weak. It checks the counts but not the cost, so a wrong average with unequal counts would pass. **Fix:** also `assert uneven[5] == "+0.150"`, which is 0.7 − mean(0.5, 0.6), and `uneven[0] == "a"`. |
| `:30-31` | Three runs on each side with clearly separated costs give `RECEIPT` | Yes | Weak. It's the only verdict other than "too few runs". An implementation that returns `RECEIPT` whenever n ≥ 3 would pass. **Fix:** add a 3-vs-3 case with overlapping or tied costs, such as `(0.5, 0.6, 0.7)` against `(0.5, 0.6, 0.7)`, and assert it is **not** `RECEIPT`. If a sign matters, add a case where removing the piece makes it cheaper. |
| `:32-34` | The CLI with `--rent-csv` exits 0 and its first line is the header | Yes | Weak smoke test. If the flag doesn't exist, argparse exits non-zero and this fails. But the command prints whatever the repo's real data produces, so output that is only the header passes. The command also depends on the current directory, because the path is relative. **Fix:** check that the CLI prints the same text as calling `bench.rent_csv(...)` directly on the same rows, or at least that every line has 7 columns. |
| `:35` | `rent_selftest()` and `exam_selftest()` return truthy | Unknown | NOT CHECKED. If either one returns `True` without checking anything, this line asserts nothing. It also doesn't test `rent_csv`. **Fix:** check that both selftests can fail on bad input. If not, drop this line from this grade. |

## Summary
- **Real tests:** `:20`, `:22`, `:24`, `:25`. All of them fix exact values.
- **Use the code under test as their answer key:** `:26` and `:27`. Replace them with a fixed count and a fixed order.
- **Pass even when the behaviour breaks:** `:29` (cost never checked), `:31` (no negative case), `:34` (header only), and possibly `:23` (WRONG verdict).
- **Could assert nothing:** `:35`, and the whole file if it is run with `-O`.
