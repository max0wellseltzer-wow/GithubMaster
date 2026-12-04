# Where the one-call driver breaks, and what a fallback costs (2026-12-04)

What this page holds: 4 bug-fix fixtures built so that a driver that sends only the files the tests import cannot
see the cause, and 48 real runs of four arms on them (haiku, 3 reps). Arms and scoring are those of
`../2026-12-04_lace-3-code-drives/drive.py`.

## Fixtures (`fixtures/`, reference fixes in `reference/`)

| fixture | where the bug is | what the driver collects |
|---|---|---|
| fx-datafile | a rate in `ledger/data/fees.json`; no .py needs changing | `ledger/fees.py` |
| fx-registry | `ledger/handlers/transfer.py`, loaded by name through `importlib` | `ledger/api.py`, `ledger/errors.py` |
| fx-deep | `ledger/rates.py`, four imports down from the test | `ledger/statement.py`, `ledger/totals.py` |
| fx-twostage | two bugs in two imported modules; `pytest -x` shows only the first | both bug files (it sees them) |

Each fixture has decoy modules, so an explorer has to search. Each was built and checked by a workflow: a builder,
then adversarial reviewers. Then, by hand:
- every fixture fails before the reference patch and passes after it;
- one README that stated both rounding rules was cut;
- the fixture names were taken out of the README titles.

Reviewers found that the tests of fx-datafile and fx-deep allow a workaround, for example overriding the rate in
code instead of fixing the JSON. So `drive.py` also records which files each fix changed:
- "fixed where the reference fixes" = the fix changed every file the reference patch changes;
- a right answer that fails this is a workaround.

## Results (`rows.jsonl`; `python -I -B ../2026-12-04_lace-3-code-drives/drive.py --table rows.jsonl`)

| fixture | arm | right | fixed where the reference fixes | median calls | mean $ | $ per right |
|---|---|---|---|---|---|---|
| fx-datafile | agentic | 3/3 | 3/3 | 6 | 0.0045 | 0.0045 |
| fx-datafile | lean | 3/3 | 3/3 | 8 | 0.0026 | 0.0026 |
| fx-datafile | driver | 0/3 | 0/3 | 2 | 0.0016 | - |
| fx-datafile | hybrid | 3/3 | 3/3 | 7 | 0.0057 | 0.0057 |
| fx-deep | agentic | 3/3 | 3/3 | 13 | 0.0060 | 0.0060 |
| fx-deep | lean | 3/3 | 3/3 | 11 | 0.0033 | 0.0033 |
| fx-deep | driver | 0/3 | 0/3 | 2 | 0.0018 | - |
| fx-deep | hybrid | 3/3 | 3/3 | 13 | 0.0070 | 0.0070 |
| fx-registry | agentic | 3/3 | 3/3 | 5 | 0.0039 | 0.0039 |
| fx-registry | lean | 3/3 | 3/3 | 5 | 0.0020 | 0.0020 |
| fx-registry | driver | 0/3 | 0/3 | 2 | 0.0014 | - |
| fx-registry | hybrid | 3/3 | 3/3 | 7 | 0.0053 | 0.0053 |
| fx-twostage | agentic | 3/3 | 3/3 | 11 | 0.0057 | 0.0057 |
| fx-twostage | lean | 3/3 | 3/3 | 6 | 0.0027 | 0.0027 |
| fx-twostage | driver | 1/3 | 3/3 | 2 | 0.0018 | 0.0054 |
| fx-twostage | hybrid | 3/3 | 3/3 | 2 | 0.0031 | 0.0031 |

## What it says

- **The driver breaks exactly where it cannot see:** 0 of 9 when the cause is in a data file, a module loaded by name,
  or four imports down. It failed cleanly: in those 9 runs it changed no file at all, so no workaround slipped
  through.
- **Two stages are partly within reach:** the retry with the new failure text found the second bug's file every time
  (both files changed, 3 of 3), but the tests passed in only 1 of 3.
- **The hybrid is always right, but it costs more than an agentic session whenever the driver fails.** The
  driver's wasted calls add $0.0010 to $0.0014 per fix, so the hybrid pays only when the driver usually succeeds.
  Break-even, with a wasted driver costing about $0.0016:
  - against a plain agentic session ($0.0045), the driver must succeed in more than about 36% of fixes;
  - against a lean session ($0.0026), the hybrid with an agentic fallback needs about 78%;
  - a hybrid that falls back to a lean session needs about 62%.
- **Lean is the robust winner:** 12 of 12 right, at 0.47 to 0.58 of the agentic cost, with nothing to guess about
  the task's shape. It made about as many calls as agentic, or fewer (more on fx-datafile: 8 vs 6), so its saving is
  the start load, as in lace-3.
- Nothing here tells in advance whether a test's imports reach the cause. The "wide" arm (below) tests the obvious
  fix for a small project: send everything.

## Send the whole project instead (`rows-wide.jsonl`), and a bigger model (`rows-sonnet.jsonl`)

**wide** = the driver, but it sends every non-test text file (here 4 to 14 KB, data files included) in place of the
files the tests import.

| fixture | haiku wide: right | mean $ | sonnet driver: right | mean $ | sonnet wide: right | mean $ |
|---|---|---|---|---|---|---|
| fx-datafile | 2/3 | 0.0019 | 0/1 (+1 timeout) | 0.0195 | 2/2 | 0.0156 |
| fx-deep | 3/3 | 0.0013 | 0/2 | 0.0203 | 2/2 | 0.0153 |
| fx-registry | 3/3 | 0.0008 | 0/2 | 0.0148 | 2/2 | 0.0173 |
| fx-twostage | 3/3 | 0.0029 | 2/2 | 0.0326 | 2/2 | 0.0540 |

Every right answer fixed the reference's files. The wrong ones changed nothing, except one sonnet driver run that
edited `ledger/totals.py` and still failed. No workaround passed.

- **Sending the whole small project fixes the blind spot:** haiku wide was right 11 of 12. It was cheaper than the
  lean session on three of four fixtures: $0.0008 to $0.0020, against lean's $0.0020 to $0.0033. On fx-twostage it
  cost $0.0029 against lean's $0.0027. Its one miss (fx-datafile)
  changed nothing.
- **A bigger model cannot see what it is not sent:** sonnet with the import-only driver was right 0 of 5 where the
  cause was out of view, the same as haiku. Given everything, sonnet was right 8 of 8, at 8 to 22 times haiku wide's
  price. That is dearer than a lean haiku session on every fixture.
- **What this means:** what the driver is sent matters more than which model reads it. For a project small enough
  to send whole, the single call beats every session arm on cost at about the same correctness. For a project too
  big to send, the lean session is the safe default, and the import-following driver is a gamble that pays only if
  it usually reaches the cause (see the break-even above).
- [IMAGINED] The deciding number is project size. Somewhere above these 14 KB, a whole-project prompt costs more
  than a lean session's searches. That threshold was not measured.

## Limits

haiku 3 reps (sonnet 2), 4 small fixtures (4 to 14 KB of project). The break-even figures assume these fixtures' costs.
