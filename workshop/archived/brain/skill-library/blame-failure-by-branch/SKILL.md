---
name: blame-failure-by-branch
description: "When a tree that merged several branches has failing tests, run only those tests on the base and on each branch alone - one detached worktree per ref, one test process at a time, worktrees removed afterwards - and print a table saying which branch breaks each test (BLAME), whether it was red before (PRE-EXISTING), whether only the combination breaks it (INTERACTION, with --merged) or it does not reproduce. Use this whenever a full check after a multi-branch merge or wave landing shows failures, before writing an erratum for a failure, when asked 'which branch broke this?', or before reverting a merge. Also single-change mode (blame_tests.py single) - one change of mine, red tests in my scratch clone - base clone vs my clone vs live says MINE, LOCATION (the clone's place) or PRE-EXISTING; use it when you wonder whether failures come from my change or from this clone's location."
---
# blame-failure-by-branch

## The problem
On 2026-10-15, after the wave merges: "Three tests fail on the merged tree out of 1,477. I'll find which branch
causes each by running just those tests on each branch alone." A hand loop did it and found "each failure comes
from its own branch, and neither branch had been checked on Windows". Each fix then went into the right branch's
erratum. The loop is easy to get wrong: running on the live checkout (switching branches under a peer session),
running the whole suite per branch on a 3.9 GB machine, or forgetting the base (a test already red on main is
nobody's fault) and the combination case (green on each branch, red only together).

## Procedure
1. Collect the failing test ids from the merged tree's full check output (keep the whole output, not the tail).
2. Run the blame with the merged ref so interactions are confirmed:
   `python blame_tests.py --repo <repo> --base origin/master --branches <b1>,<b2> --merged HEAD --test <id> ...`
   It never touches the live checkout: each ref gets its own detached worktree, removed and pruned at the end.
3. Read the verdicts:
   - BLAME b: the fix and the erratum belong to branch b's project (decision-renumber's next_free_id.py for the id).
   - PRE-EXISTING: red on base already - a separate erratum, not part of this landing.
   - INTERACTION: two branches each fine alone; write it up as such and fix in the merge commit.
   - NOT-REPRODUCED: green when run alone everywhere - suspect test order or shared state; re-run in the full
     suite before calling it flaky.
4. Machine limits: it runs one test process at a time already; do not start another check meanwhile
   (the PC has 3.9 GB RAM). For heavy suites pass `--workdir` on the same drive and keep the list short.
5. Put the table in the landing report.

## Usage
```
python blame_tests.py --repo C:\Autotrade\tv-blend --base origin/master --branches origin/claude/blend-v3,origin/claude/gt35 ^
       --merged HEAD --test tests/test_stack.py::test_window --test tests/test_gt.py::test_threshold
test                                   origin/master  origin/claude/blend-v3  origin/claude/gt35  HEAD   verdict
tests/test_stack.py::test_window       PASS           FAIL                    PASS                FAIL   BLAME origin/claude/blend-v3
tests/test_gt.py::test_threshold       PASS           PASS                    FAIL                FAIL   BLAME origin/claude/gt35
python blame_tests.py --selftest
```
`--cmd` changes the runner (default `{python} -m pytest -q -p no:cacheprovider {test}`); exit codes in
`--absent-codes` (default 4,5 = pytest usage error / no tests collected) read ABSENT, not FAIL.

## Single-change mode: my clone vs a base clone vs live (added 2026-10-24)
No merge, one change of mine, and red tests in my scratch clone. Three causes look the same: my change, the clone's
LOCATION (a scratch clone sees the scratchpad as the workspace root, a sibling project is missing), or a test that
was already red. On 2026-10-21 the session answered it by hand twice: a whole-suite rerun without the new file
(L5330, background, tens of minutes) and "Ten failures. I need to know whether they come from my change or from
this clone's location" (L7368, tv-core anchor tests).
```
python blame_tests.py single --mine <scratch>\core198 --base-ref origin/master --live C:\Autotrade\tv-core ^
       --test tests/test_core.py::test_anchor_flags_changed_tests
```
The base is a detached worktree of MY clone's repo at the ref, made as a SIBLING of my clone (same location, so
location effects cancel) and removed afterwards; `--base-dir` takes an existing base clone instead. Verdicts:
MINE (green on base, red with my change), NEW-TEST (red in mine, absent on base), LOCATION (red in both clones,
green live - see land-a-change sibling_preflight.py), PRE-EXISTING (red live too), NOT-MINE (base red, no --live
given), NOT-REPRODUCED. Running a test in the live checkout can write files there: pass `--live` only for tests you
know are read-only, and never while a peer holds that repo. Selftest 15/15 (6 new; planted: without --live a
base-red test must read NOT-MINE, never MINE). Not run on a real repo yet (it runs real tests; the machine was shared).

## Proof
`--selftest` (about 35 s on this PC): 9 checks on a throwaway repo with four branches and a merged ref -
BLAME a, BLAME b, an INTERACTION between c and d, a PRE-EXISTING failure, an ABSENT test, worktrees removed and
pruned, the checkout left on main and clean, an unknown ref refused before any worktree is made. Planted 4,
caught 4 (base check removed, merged-red check removed, ABSENT folded into FAIL, worktree not removed).

Pairs with landing-inbox, land-a-change, windows-port-audit (most 10-15 blames were Windows-only failures),
decision-renumber (next_free_id.py), speciation (how far the branches drifted), long-job (for a long run).
