---
name: own-writes-guard
description: Build test-isolation guards that record only THIS test process's writes at the single write chokepoint (wrap the one method every write passes, e.g. tv_core Chain._write_many) instead of diffing shared files before and after - because scheduled tasks and peer sessions legitimately append during a long check, and a byte diff blames the tests for them. Generates the conftest.py session fixture, proves it on ours / foreign-append / rewrite cases, and audits every project's conftest for SNAPSHOT_DIFF guards (false alarms) and REDIRECT_ONLY projects (no session guard at all). Use this whenever a "tests must not write the real X" guard is written or fails, when a check fails because a shared file changed during the run, when a scheduled task or another session writes the same files tests protect, and before adding a before/after snapshot assertion. Companion to check-under-concurrent-writers and live-root-pollution-guard (whose snapshot-diff approach is the one that failed here).
---

# own-writes-guard

From session beadd1d3 (2026-10-19): the tv-forge check ended "689 passed and 1 error". The error was its guard
`_shared_chains_untouched`, which compared the shared chain files' bytes before and after the run - and the
hourly task `Autotrade\tv-forward-1h` had appended its tick to shared/registry.chain.jsonl during the 73-minute
check. The fix (now in C:\Autotrade\tv-forge\tests\conftest.py and C:\Autotrade\tv-lens\tests\conftest.py):
"Every chain write goes through `Chain._write_many`, so the guard can record this process's own writes exactly",
and any change that is not a pure append still fails, whoever made it. Scheduled tasks are writers too.

## Procedure

1. Find the chokepoint: the one function every write to the protected files passes through. If there is none,
   that is the first fix (route writes through one function), not a snapshot diff.
2. `snippet` prints the session fixture for it: wrap the method, note calls whose target lies in the shared
   folder, restore the method at teardown, then fail on (a) any own write and (b) any shared file that was
   rewritten rather than appended to.
3. Paste it into the project's tests/conftest.py, run that project's tests once (when the machine is free), and
   keep the three-case selftest below as the proof that the pattern works.
4. `audit` the workspace: replace every SNAPSHOT_DIFF guard; consider a guard for REDIRECT_ONLY projects
   (tv-forge errata E17: a module-scoped fixture wrote to the real registry before the per-test root redirect).

## The tool

```
python own_writes.py snippet                       # defaults: tv_core.chain Chain._write_many, AUTOTRADE_ROOT, shared/*.chain.jsonl
python own_writes.py snippet --module pkg.store --cls Store --method _append --path-attr path --subdir state --glob "*.jsonl"
python own_writes.py audit C:\Autotrade            # exit 1 if any SNAPSHOT_DIFF guard exists
python own_writes.py --selftest                    # 10 checks
```

Pure stdlib. The selftest executes the GENERATED snippet (with a stub `pytest.fixture`) against a fake log class
in a temp folder; file names avoid `.chain.jsonl` so the tv-guard hook has nothing to block.

Selftest (2026-10-19): `[own-writes-guard] selftest 10/10 PASS` - own write caught; foreign append (the hourly
task) passes; rewrite caught; a write outside the shared folder passes; the method is restored; the old
snapshot-diff guard reproduces the false alarm; the audit classifies OWN_WRITES, SNAPSHOT_DIFF, APPEND_ONLY,
REDIRECT_ONLY and ignores unrelated fixtures.

Real-data receipt (2026-10-19, read-only audit of C:\Autotrade, 2 s):
```
OWN_WRITES     tv-forge/tests/conftest.py:49  _shared_chains_untouched
OWN_WRITES     tv-lens/tests/conftest.py:49  _shared_chains_untouched
REDIRECT_ONLY  tv-blend/tests/conftest.py:9  'AUTOTRADE_ROOT'
REDIRECT_ONLY  tv-screener/tests/conftest.py:54  'AUTOTRADE_ROOT'
... (also tv-forward, tv-guard, tv-harvest, tv-lab, tv-ledger, tv-tests)
[own-writes-guard] 10 conftest rows: OWN_WRITES 2, SNAPSHOT_DIFF 0, APPEND_ONLY 0, REDIRECT_ONLY 8
```
No snapshot-diff guard is left; eight projects rely on the per-test redirect alone. The PRE-fix tv-forge guard
(copied out of the failing log scratchpad\forge_full.txt into a temp conftest) audits as
`SNAPSHOT_DIFF  tv-forge-old/tests/conftest.py:5  _shared_chains_untouched` with exit 1 - the audit would have
flagged it before the 73-minute check did.

## Uses and limits

- It only sees writes that pass the wrapped method. A test that opens the file directly is caught only if it
  rewrites (not appends); if that matters, also wrap the lower-level writer.
- A foreign process that REWRITES a shared file mid-check still fails the run; that is deliberate (a rewrite of
  an append-only record is a real fault), but the message cannot say who did it.
- The audit is a heuristic over AST shapes (snapshot reads, equality compares, attribute patching); read the
  flagged fixture before changing it.
