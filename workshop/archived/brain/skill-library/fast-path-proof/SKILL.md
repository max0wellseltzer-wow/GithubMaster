---
name: fast-path-proof
description: How to prove a fast path (a cache, a pre-filter, a shortcut that skips work) gives the same answer as the slow path - including when the cache is incomplete, behind, or damaged. Use before trusting or shipping any cache, index, summary table or skip-if-unchanged check, and whenever a fast answer and a slow answer are compared - including "can we cache/memoize this pure function without risking wrong answers?".
---

# fast-path-proof

Born from a real miss (2026-10-11): `screen_fast` read a table that was only partly filled and returned 969 stocks where the
exact screen returned 3,451. My earlier "same hits as the exact path" check had run only on indicators that happened to be fully
populated. A comparison on the best case proves nothing about the worst case.

1. **Name the three states of any cache:** complete and current; incomplete (holes); behind (older than its source). A NULL or a
   missing row must be told apart from "the real answer is undefined". If it cannot be told apart, add a marker (here
   `<indicator>.__has` = the date of the bar the values belong to).
2. **The fast path must prove its own validity before it answers.** Cheap check first (compare markers with the source); if the
   proof fails, take the slow path and say so (`fast_note`). A wrong fast answer is worse than a slow right one.
3. **Test the equality on damaged inputs, not just clean ones:** holes in the table, a table a day behind, a table without the
   marker column, a record with the right first byte and the wrong last byte, same size and different time, same time and
   different size. Each test must also name which path ran.
4. **Plant the bug:** remove the validity check and watch a test fail; change `!=` to `is None` and watch a test fail. A guard
   no test can break is decoration.
5. **Document the price of every shortcut** in the docstring, with the measured gain (stat check: 25 ms -> 0.9 ms) and the
   exact case it cannot see (an edit that keeps size and timestamp), plus the switch that turns the shortcut off (`--verify`).
6. **Repair path:** every cache needs a rebuild command that recreates it from the source, and the nightly chain runs it
   whenever a different job could have written the source without the cache.
7. **When another session finds a mismatch, reproduce it with numbers on the real data before replying** (hits per path, missed
   count), then fix the cause and the check, then tell them the commit.

## The tool (ships with this skill)
```python
from fast_path_proof import Case, prove, guard_is_load_bearing, file_signature_cases
cases = [Case("clean", "complete", x1), Case("holes", "incomplete", x2),
         Case("a day behind", "behind", x3), Case("no marker", "damaged", x4)]
report = prove(slow_fn, fast_fn, cases)      # fast_fn(x) -> (answer, "fast" | "slow")
assert report["ok"] and guard_is_load_bearing(slow_fn, fast_fn_without_validity_check, cases)
```
`python fast_path_proof.py --selftest`

Fails if any answer differs, if the fast function does not say which path ran, if one of the four cache states has
no case, or if the clean case never takes the fast path; `guard_is_load_bearing` passes only when the proof fails on
the mutant with the validity check removed. `file_signature_cases` builds the size+mtime traps for skip-if-unchanged checks.

## Memoizing a pure function (merged from catalyst)

For the simple case - make repeats of a PURE function fast - memoize with `lru-cache` (`memoize` decorator, hit/miss stats) and prove cached == fresh on a sample of probes with `clone-check`. Only memoize pure functions: caching an impure one changes the answer by definition. A whole fast path with incomplete/stale/damaged states still needs the proof above.
