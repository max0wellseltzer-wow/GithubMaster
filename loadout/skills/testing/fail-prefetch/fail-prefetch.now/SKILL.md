---
name: fail-prefetch-now
description: Runs the tests once and hands over failing lines and the source files they import. Use when asked to 'fix the failing tests', a session starts red, or before exploring an unfamiliar bug.
---

# Fail prefetch (now)

Runs the test hook once by hand. If tests fail, it prints the failing lines and the repo files those tests
import, so you read those first and do not explore. Silent when everything passes.

## Steps

1. Go to the repo root.
2. Run the hook as a session start would:
   ```bash
   echo '{"source":"startup"}' | python3 -S -B {{GHM}}/loadout/kits/test/tests/tests.autotest/tests_hook.py --start
   ```
3. Read the output:
   - Nothing printed: every test passed, or the repo has no `tests/` folder, or pytest is not installed.
     Confirm with `python3 -m pytest -q --tb=line -p no:cacheprovider`.
   - A line `Failing tests at session start`: read the listed files first, then the failing tests.
4. The run is capped at 60 seconds. For a slower suite, set the cap higher for this one run:
   `GHM_TESTS_SECONDS=300` before the `echo` command.
5. Fix the code, then run the project's tests again to confirm.

## Report

```
TESTS:    <n passed, n failed> | not run (<why>)
READ FIRST: <files named by the hook, or none>
FIXED:    <what changed, and the test that now passes>
```

## Rules

- This only reads and runs tests. It writes nothing into the repo.
- Start with the listed files. Only then open anything else.
- For every session in this repo, use `fail-prefetch-session` instead.

## When

At the start of a bug-fix session, run the repo's tests once and hand over the failing lines plus the source files those tests import, so the work starts on the right files. Use when asked to fix failing tests, when a session starts with a red suite, or before exploring an unfamiliar bug. Installs nothing.
