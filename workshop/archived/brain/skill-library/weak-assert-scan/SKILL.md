---
name: weak-assert-scan
description: Scan test files for assertions that can never fail (or True, assert a tuple, x == x, asserts under if False) or can pass for the wrong reason (or-branches, short needles searched in whole output). Use after writing any test, before registering tests, and when a new test passed on its first run.
---

# weak-assert-scan

Four times in two days (2026-10-11..13) Claude wrote a test assertion that could not fail: `... or True` twice,
`out == "" or "0 days" in out`, and a conditional expression that always took the true branch. Each was only found later
by eye or by a planted bug that survived. A test that cannot fail is worse than no test: it reports green.

## Run
```
python ~/.claude/skills/weak-assert-scan/scripts/weak_asserts.py <test file or folder> [...]
```
Exit 1 when any ERROR is found. ERROR = can never fail: `always-true` (`assert True`, `assert (cond, "msg")`, a
non-empty literal), `or-constant` (`a or True`), `self-compare` (`x == x` with no calls in it; `f(1) == f(1)` is a
legitimate determinism test and stays quiet), `dead-assert` (inside `if False:`).
WARN = read it: `or-branches` (either side passes - often fine, e.g. "equal, or both NaN"), `ifexp`, `bare-in` (a needle
under 12 characters searched in a whole output, which can match a different message - "check passed" also matched
"...the clone's check passed on" and hid a planted bug in land-a-change's land.py).

First real run (2026-10-13): 269 test files across tv-screener, tv-core, experiments and the skills: 0 errors after the
determinism exception, 84 warnings (27 bare-in, 15 or-branches in tv-screener alone) - worth a pass, not an alarm.

## Then
- Fix every ERROR: assert the exact value or the exact line.
- For a WARN you keep, make it obvious why (a comment: `# NaN != NaN`), so the next reader does not "fix" it.
- Pair with `plant-the-bug`: a weak assertion shows up there as a survivor; this finds it before the mutants run.
Tests: `scripts/test_weak_asserts.py` (22 tests; 11 of 11 planted bugs caught). Stdlib-only check: `python scripts/weak_asserts.py --selftest`.
