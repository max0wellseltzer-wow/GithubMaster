---
name: check-under-concurrent-writers
description: Run a long check (check_all, one project's pytest) while other Claude sessions are active without mistaking a peer's pen write for a code fault - hold the pen for the whole check, snapshot the shared chains before and after, and when the session guard says "a test wrote to the real shared chains", list the foreign chain entries inside the run window and judge it CONCURRENCY_ARTIFACT (rerun that project holding the pen) or REAL_FAULT. Use this whenever a check runs while another session may claim the pen, whenever a check fails with "wrote to the real shared chains", when tv-forge or tv-lens shows exactly 1 error after all tests passed, or before calling such a failure red.
---
# check-under-concurrent-writers

## The problem (2026-10-15)
tv-forge's check reported "689 passed, 1 error in 6524s ... a test wrote to the real shared chains: writer.chain.jsonl".
tv-lens had the same single error: "Another session ('skills-sync') released my pen on your authority and wrote to the pen
log mid-test". No test had written anything. The session-scope guard in tests/conftest.py hashes every
shared/*.chain.jsonl at start and end, so ANY pen claim/release by a peer during the run turns the run red. Cost: a
1 h 49 m forge run, a second rerun, and Max asking "What is the hold up?". writer-pen covers claiming the pen for a
landing; nothing covered a check being polluted by other writers.

Real run of the tool on that window (registry: tv-lens ended 20:57:45Z, tv-forge ended 22:51:02Z):
`window C:\Autotrade\shared --since 2026-10-15T20:57:45Z --until 2026-10-15T22:51:02Z --mine max-a1` listed writer.chain
seq 375/376 ("skills-sync 2", 21:43-21:44Z) and 377/378 ("forward tool pass", 22:14-22:15Z): VERDICT FOREIGN, exit 3.

## Procedure
1. Before a check longer than a few minutes, claim the pen for the WHOLE check (label says "check <project>"), not just
   for the landing; gate on the claim exit code (writer-pen). If the pen is held, run only projects whose conftest has no
   shared-chain guard, or wait.
2. Note T0 (UTC) and snapshot: `python chain_window.py snapshot C:\Autotrade\shared > before.json`.
3. Run the check with its full output kept in a file (`*> check.log`).
4. Note T1. If anything is red, `python chain_window.py diff before.json C:\Autotrade\shared` (which chains moved), then
   `python chain_window.py window C:\Autotrade\shared --since T0 --until T1 --mine <your label> --mine <project> --log check.log`.
5. Act on the exit code: 4 CONCURRENCY_ARTIFACT -> not a code fault; rerun ONLY that project holding the pen, and say so
   in the report. 5 REAL_FAULT -> a test really wrote to a real chain; fix the test. 0/3 -> the failure is something
   else (read it).
6. Release the pen after the check (or keep it straight through the landing).

## Tool
```
python chain_window.py snapshot <shared dir> > before.json        # records/size/last seq/last hash per chain
python chain_window.py diff before.json <shared dir>               # MOVED writer.chain.jsonl: 2 new ...  (exit 3 if moved)
python chain_window.py window <shared dir> --since T0 --until T1 [--mine LABEL ...] [--log check.log]
  FOREIGN writer.chain.jsonl seq 375 CLAIM 2026-10-15T21:43:43Z pid 8252 'skills-sync 2: ...'
  VERDICT: CONCURRENCY_ARTIFACT (rerun this project holding the pen)     -> exit 4  (5 REAL_FAULT, 3 FOREIGN, 0 CLEAN)
python chain_window.py --selftest                                   # 12 PASS lines, synthetic chains in a temp dir
```
Read-only: it never writes a chain and never calls tv_core.writer. Reads UTF-16 logs (PowerShell Tee) and skips a torn
last line. Planted 5, caught 5 (window bound, MINE marking, REAL_FAULT test, UTF-16 sniff, torn-line tolerance); one
further mutant (`bool(mine) and`) was equivalent and is not counted.

Pairs with writer-pen (the pen and pen_history.py), land-a-change, long-job (check_eta.py).
