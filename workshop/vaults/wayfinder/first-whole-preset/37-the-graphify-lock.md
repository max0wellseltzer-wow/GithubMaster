type: result (one fix, one sweep)
status: closed for graph_fresh.py; the no-retry renames below are leads
files: `loadout/kits/find/graphify/graphify.base/graph_fresh.py` (begin() and its selftest)

# 37-the-graphify-lock: the code graph's lock, as Windows refuses it

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

graph_fresh.py took its rebuild lock with `os.open(O_CREAT|O_EXCL)` and caught only FileExistsError. On Windows,
creating a file another process is deleting raises PermissionError. ledger.record lost rows to this race in CI on
2026-11-30; ledger.record, memory.changelog and index.bloom were fixed by catching PermissionError and trying again.
graph_fresh.py now does the same: up to 100 tries, 0.05 s apart, on PermissionError, and the last refusal is raised as before; FileExistsError still
means "another hook is rebuilding it". Before the fix the PermissionError left begin(), and the hook printed "the code
graph was not checked" instead of rebuilding.

## Results
| What | Result | Command |
|---|---|---|
| selftest, fixed file | GRAPH FRESH OK, 3 runs of 3 (0.79 to 0.81 s each) | `python -B loadout/kits/find/graphify/graphify.base/graph_fresh.py --selftest` |
| new selftest on the file before the fix (begin() from the commit before, this selftest spliced in, scratch copy) | GRAPH FRESH FAILED, exit 1: "a lock another rebuild was deleting was not taken on the retry" and 6 more | same, on the scratch copy |
| mutations (scratch copies): caught then `break`; `range(1)`; `range(2)`; raise on the first refusal; no sleep; last refusal swallowed; FileExistsError retried | all 7 FAILED, exit 1 | same, on each copy |
| sweep: `os.open(...O_EXCL...)` in loadout/ and workshop/bench/ | 4 sites; 3 already catch PermissionError, graph_fresh.py was the 4th | `grep -rn "O_EXCL" loadout workshop/bench --include=*.py` |
| sweep: os.replace inside a retry that misses PermissionError (ast scan of every try around a rename) | 0. fractal.py, seen_bloom.py, changelog.py, ledger.py catch PermissionError; doctorGHM.py catches OSError and gives up on purpose | scratch ast scan, not kept |
| sweep: renames with no try or loop at all | 12 hits; 11 are a different weakness (no retry at all). seen_bloom.py:96 is the last try after 200 retries: safe | `python -B workshop/bench/wintrapsGHM.py --rule rename-no-retry` |

The test, in the posix part of the selftest, patches `os.open`, `time.sleep` and `subprocess.Popen`. Three cases:
the lock is refused 3 times, then must be taken after 3 sleeps of 0.05 s or more, and both repos rebuilt; the lock
is always refused (sleep made a no-op), and keep() must raise after exactly 100 tries; a fresh lock another hook
holds, in a repo that is behind, must be left in under 0.5 s with no sleep and no rebuild started.

## Result and lead
Result: the fix, and a test that fails without it on Linux (seen above). Lead: that it holds on Windows. It was not
run there; the test only stands in for Windows' answer.

Leads, not fixed (no test of the same kind written; each is a rename with no retry, so a reader holding the file
open on Windows makes it raise): loadout/ghmGHM.py:115 and :116, graphify.cloud/install.py:81,
index.sessions/sessions.py:105, index.trigram/trigram_index.py:72, route.card/card_patch.py:75,
memory.graph/memory_links.py:151, trim.checkline/check_line.py:76, trim.diff/trim_diff.py:61,
loadout/settings_merge.py:105, workshop/bench/benchGHM.py:3119 (not mine to edit).

## Weakest point
A folder that always refuses (read-only) now waits about 5 s (100 tries) before the PermissionError leaves, and
the hook says "the code graph was not checked" as before. The selftest proves the raise and the 100 tries, with
sleep stubbed out; the real 5 s is not timed. Without the raise the hook would say "The code graph was rebuilt"
for a rebuild that never started (seen in the mutant below).

## Next decider
Run the selftest on Windows (CI's windows job, if it runs piece selftests): a race made real, two hooks at once.

## Not verified
- Windows itself; the PermissionError is simulated.
- That the 11 no-retry renames are reachable by a second process at once.
- wintrapsGHM has no O_EXCL rule; the O_EXCL sweep was a grep, so a lock written another way (mkdir, a variable
  holding the flags) would be missed.

## Second reader
A skeptic ran mutants of the fixed file; three findings, all reproduced (each mutant printed GRAPH FRESH OK, exit 0).
- One refusal let `range(2)` and a retry with no sleep pass. Fixed: the test refuses 3 times and records every
  sleep; the lock must be taken after 3 sleeps of 0.05 s or more. Both mutants now fail.
- Swallowing the 100th refusal (`raise` to `break`) passed, and the hook then said "The code graph was rebuilt
  (there was no graph)." for a lock never taken. Fixed: an always-refused case requires keep() to raise after
  exactly 100 tries. The mutant now fails with that very line.
- Retrying on FileExistsError passed. Fixed: a case with another hook's fresh lock in a stale repo requires
  begin() to return in under 0.5 s, sleep never, and start no rebuild. The mutant took 5.04 s and now fails.
Of the skeptic's 9 mutants, 6 fail the selftest now. `noPopenbreak` (continue after Popen) still passes: its next try hits its
own lock and stops, so it acts the same. `perm_break` as generated split a comment and was a SyntaxError (exit 1, but
not a test result); a working `break` on PermissionError fails the selftest.
