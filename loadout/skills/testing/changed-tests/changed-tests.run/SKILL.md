---
name: changed-tests-run
description: Runs only the tests the change could affect, including importers. Use when asked to 'run the tests for what changed', before committing, or when the full suite is slow.
---

# Changed tests (run)

Runs the tests of what changed, one test file at a time. A test runs when it changed itself or imports a
changed file's module. A test that reaches the change through a file it does not import is NOT run: see Rules.

## Steps

1. Go to the repo root (the folder git reports as top level).
2. Run the selector:
   ```bash
   python3 -B {{GHM}}/loadout/kits/test/lift/lift.changed/changed_tests.py
   ```
   It takes the files changed, new or deleted since the last commit, plus the ones changed by commits not yet
   pushed. Each test runs alone: `python -m pytest -q <file>` when pytest is there, else `python <file>`.
3. To test a list instead of git's changes: add `--changed <file> <file> ...`.
4. Exit 0: every selected test passed. Exit 1: each failing test is named with its last lines.
5. Fix the failure and run the same command again. Do not edit the test to make it pass.
6. Report the counts and the failing test names.

No model is used. The cost is the run time of the selected tests only.

## Report

```
CHANGED:  <n> files
RAN:      <n> tests (<names>)
RESULT:   pass | FAIL: <test name> (<last line>)
NOT RUN:  <changed files no test imports, or none>
```

## Rules

- A changed file with no test importing it is not covered by this run. Say so under NOT RUN.
- Before a release or after a change to shared code, also run the full suite.

## When

Run only the test files that the changed code could affect, instead of the whole suite, before a commit or at the end of a session. Use when asked to run the tests for what changed, before committing, or when a full run is slow. Runs the changed tests and every test that imports a changed module.
