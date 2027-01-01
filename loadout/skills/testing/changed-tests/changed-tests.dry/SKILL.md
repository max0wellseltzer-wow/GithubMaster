---
name: changed-tests-dry
description: Names which tests a change would run, without running them. Use when asked "what tests cover this change", or before a slow suite. Prints why for each test.
---

# Changed tests (dry)

Shows the test selection only. Nothing is run, so it is instant and free.

## Steps

1. Go to the repo root.
2. For the git changes since the last commit:
   ```bash
   python3 -B {{GHM}}/loadout/kits/test/lift/lift.changed/changed_tests.py --dry
   ```
3. For a chosen list of files, to see what they would select:
   ```bash
   python3 -B {{GHM}}/loadout/kits/test/lift/lift.changed/changed_tests.py --dry --changed <file> <file>
   ```
4. Read the line that says how many files changed and how many tests import them. Read each selected test name.
5. If the selection looks too small, check the file's imports by hand before trusting it: the selector follows
   plain `import` and `from ... import` lines only, not dynamic imports or config-driven loading.
6. Report the selection. Run it for real only when the user says so: `changed-tests-run`.

## Report

```
CHANGED:  <files>
SELECTED: <test names, with why each: changed itself | imports <module>>
MISSED?:  <files that may be reached another way, or none>
```

## Rules

- A dry run proves the selection, not the tests. Nothing has passed or failed yet.
- Outside git, the selector takes every file under the folder (except hidden folders and node_modules). Say so.

## When

Name which tests would run for the changed files without running any of them, to check the selection before a long test run or to answer which tests cover a change. Use when asked what tests cover a change, or before running a slow suite. Prints the selection and the reason for each test.
