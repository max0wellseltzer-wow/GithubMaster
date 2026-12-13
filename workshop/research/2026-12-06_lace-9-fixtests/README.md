# lace-9: the fix-tests command, measured as shipped

Run 2026-12-06, haiku, 24 runs. Files: `measure.py` (runner, table), `rows.jsonl`.

## Question
lace-3 to lace-8 measured a lean session through research harnesses (`drive.py`). The command built from them,
`loadout/kits/limit/run/run.fixtests/fixtests.py`, adds its own prompt, permissions, guarded-file check and verdict.
lace-8's reviewers asked for a measurement of the command itself, unchanged and unmocked, before anyone relies on it.

## Method
- Fixtures: the 4 lace-4 bug fixtures (4 to 14 KB), and their lace-6 "lure" versions at 480 KB. The lure versions
  hold 3 stale copies of each file the fix changes, plus unrelated modules.
- 3 runs each, every run on a fresh temporary copy, with the command's defaults (haiku, `python -m pytest -q`).
- Right means three things:
  - the command printed FIXED;
  - the tests pass when run again by `measure.py`;
  - the files changed are exactly the files the lace-4 reference patch changes.

## Result

| fixture | runs | right | outcomes | changed = reference | mean $ | mean turns | mean s |
|---|---|---|---|---|---|---|---|
| fx-datafile | 3 | 3/3 | FIXED 3 | 3/3 | 0.0023 | 8.7 | 11.6 |
| fx-deep | 3 | 3/3 | FIXED 3 | 3/3 | 0.0035 | 11.3 | 14.1 |
| fx-registry | 3 | 3/3 | FIXED 3 | 3/3 | 0.0014 | 4.7 | 6.8 |
| fx-twostage | 3 | 3/3 | FIXED 3 | 3/3 | 0.0031 | 11.3 | 13.6 |
| fx-datafile-lure-480k | 3 | 3/3 | FIXED 3 | 3/3 | 0.0035 | 8.3 | 14.5 |
| fx-deep-lure-480k | 3 | 3/3 | FIXED 3 | 3/3 | 0.0036 | 9.3 | 13.1 |
| fx-registry-lure-480k | 3 | 3/3 | FIXED 3 | 3/3 | 0.0021 | 5.7 | 9.6 |
| fx-twostage-lure-480k | 3 | 3/3 | FIXED 3 | 3/3 | 0.0033 | 8.0 | 13.2 |
| all | 24 | 24/24 | | 24/24 | 0.0028 | 8.4 | 12.1 |

- **24 of 24 right.** Every run changed exactly the reference files, never a test, never a stale copy.
- **Mean $0.0028 a run**, $0.0014 to $0.0036 per fixture. The 480 KB lure versions cost about the same as the small
  originals: $0.0021 to $0.0036 against $0.0014 to $0.0035. That matches lace-6's lean arm ($0.0026 to $0.0033 per
  size, 190/192).
- In lace-6, sending the whole project instead was right 1 time in 18 on fx-datafile with lures. Here fx-datafile at
  480 KB with lures was right 3 of 3.

## Limits
- These are the fixtures the command was designed from. Bugs in real repos, test suites other than pytest, and
  failures whose traceback points away from the cause are not measured.
- One model (haiku), 3 runs per fixture.
- The guarded-file check (TESTS TOUCHED) never fired here, because no run edited a test. It is proven only by the
  command's selftest, which plants each case (changed, added and deleted tests, a config edit, and a crash after
  cheating).
