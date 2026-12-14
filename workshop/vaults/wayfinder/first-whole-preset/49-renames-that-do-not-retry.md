Type: result (two fixes, one sharper rule, one sweep)
status: closed for trim.diff and memory.graph; the other no-retry renames below are leads, each with its reason
files: `loadout/kits/shrink/trim/trim.diff/trim_diff.py`, `loadout/kits/remember/memory/memory.graph/memory_links.py`,
`workshop/bench/wintrapsGHM.py` (rule rename-no-retry)

# 49-renames-that-do-not-retry: the swaps Windows refuses while a reader holds the file

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

Ticket 37 left 11 renames with no retry. On Windows, os.replace onto a file another process has open raises
PermissionError. That matters only where two processes can really meet: hooks that run at once (several hooks of one
session start, or the PostToolUse hooks of parallel tool calls). A command a person runs once cannot meet itself.
Two sites are in such hooks; both now retry in the shape of graph_fresh.py's lock (100 tries, 0.05 s apart, the
last refusal raised). There is no shared retry helper a hook can import: the one in memory.changelog
(`changelog.replace`) lives in another piece, which a workspace may not have installed, and a copy of it is what the
dupes gate refuses. So each site has its own loop, inside its function.

## Results
| What | Result | Command |
|---|---|---|
| trim.diff (PostToolUse on Read): new selftest case | TRIM DIFF OK, 3 runs of 3 (after the second reader's fixes) | `python -B loadout/kits/shrink/trim/trim.diff/trim_diff.py --selftest` |
| memory.graph (SessionStart, writes graph.json, which graph_fresh reads at the same start): new selftest case | MEMORY LINKS OK, 3 runs of 3 (after the second reader's fixes) | `python -B loadout/kits/remember/memory/memory.graph/memory_links.py --selftest` |
| each new case on the old code (one os.replace, rest of the file as now; scratch copy) | both FAILED, exit 1: "a swap refused 3 times was not taken on the retry", "a swap always refused gave up after 1 tries, not 100" (+1 or 2 more) | same, on the scratch copy |
| mutants of each fix (scratch copies): old code; `range(3)`; last `raise` to `break`; no sleep; `range(50)`/49; catch FileNotFoundError instead | 6 of 6 FAILED, exit 1, in each file (12 of 12) | same, on each copy |
| the second reader's mutants of the fixes: sleep 0.5 s (trim.diff), sleep 5 s (memory.graph); last refusal returns; a fallback write | 6 of 9 FAILED; 3 still pass: catch OSError instead of PermissionError (both files), swallow FileNotFoundError (trim.diff) | `python -B mut2.py <scratch copy>` (scratchpad) |
| wintraps rename-no-retry after the change | 18 hits, 8 of them in a hook's file | `python -B workshop/bench/wintrapsGHM.py --rule rename-no-retry` |
| wintraps selftest | 9 rules, 18 planted examples, OK | `python -B workshop/bench/wintrapsGHM.py --selftest` |
| wintraps mutants (scratch copies): old in_retry (any try or loop); a try counts whatever it catches; hook tag dropped; hook tag read from the whole docstring; a rename in an except handler counts as guarded | 5 of 5 FAIL, exit 1 (first commit) | same, on each copy |
| wintraps mutants after the second reader: finally/else counts; SessionStart dropped; usage lines 2; BaseException/IOError/EnvironmentError dropped; a try alone counts; a handler that only re-raises counts; a loop outside the function counts; a try in a loop's else counts | 8 of 8 FAIL, exit 1 | `python -B mut2.py <scratch copy>` |
| every piece's selftest | SELFTESTS OK (277) | `python -B workshop/bench/benchGHM.py --selftests` |

Each new selftest case patches `os.replace` and `time.sleep`. Refused 3 times: the swap must be taken after 3 sleeps
of 0.05 s or more, and the kept copy must be the new one (trim.diff: the next read of the same text gives no diff;
memory.graph: graph.json holds the 2 memory nodes). Always refused: the call must raise PermissionError after exactly
100 tries (memory.graph: and graph.json is unchanged). Swallowing the last refusal would be wrong in both: trim.diff
would diff the next read against a copy older than the one the session saw, and memory_links would print that the
graph holds the notes.

wintraps' rule was weaker than its name. A loop counted as a retry, so a loop over files was passed
(memory.decay's archive and unarchive, 2 sites), and a try counted whatever it caught. Now a rename is guarded only
in the body of a try whose handler catches PermissionError, OSError, Exception or a bare except and has no raise,
return or break at its top level, and only when that try sits in the body of a loop of the same function (the second
reader showed a single try, or one that only re-raises, was still passed). A hit in a file
whose usage lines (the first 6 lines of its docstring) name a hook event says "(in a hook: other processes run at
once)". Before: 12 hits, at the commit before this one (run at the start of this session). After the first commit:
12 hits; 2 fixed went, 2 loop-over-files hits came. After the second reader: 18 hits, 8 in hook files; the 6 new ones
are the report writes of doctor, acupuncturist (2), coroner, pharmacist and somnologist, a single try that gives up.

## The sites, and whether two processes can meet there
| Site | Runs as | Can two meet? | Done |
|---|---|---|---|
| trim.diff/trim_diff.py (swap of the kept copy) | PostToolUse on Read; its docstring says Read hooks run in parallel | yes: two parallel Reads with the same key; one hook's read_once.load holds the copy the other swaps | fixed |
| memory.graph/memory_links.py:151 (graph.json) | SessionStart | yes: graph_fresh.py, another SessionStart hook, reads and copies graph.json at the same start; dupes_guard (PreToolUse) reads it per Edit/Write in another session | fixed |
| index.bloom/seen_bloom.py:96 | PostToolUse on every tool | yes, but it is the last try after 200 retries: raising there is meant | left (flagged, safe) |
| memory.decay/memory_decay.py:98, :123 | archive / unarchive, commands a person runs (the hook in the same file only counts reads) | not between two of ours; a note open elsewhere can refuse, and a loop half done leaves some notes moved | left: lead |
| settings_merge.py:105 | installers, once | no | left |
| graphify.cloud/install.py:93 | install, once | no | left |
| index.trigram/trigram_index.py:72, index.sessions/sessions.py:105 | `build`, a command; no hook | only if a `find` in another session holds the sqlite file during a build | left: lead |
| route.card/card_patch.py:75 | `apply`, a command; no hook | only with a second apply at once | left: lead |
| trim.checkline/check_line.py:76 | `add`, a command | no (an editor holding the note could refuse it) | left |
| ghmGHM.py:115, :116 | keep_home, folder swap when the version changes | two ghm commands at the first run after an upgrade; a retry does not help a process whose working folder is inside | left: lead |
| benchGHM.py:3119 | bench, one run | no; and the file is not mine to edit | left |
| doctorGHM.py:381, acupuncturistGHM.py:193, :218, coronerGHM.py:181, pharmacistGHM.py:232, somnologistGHM.py:193 | 5 of the 6 in SessionStart (`--start`) hook files | yes, at one start, but each writes its own file; they catch OSError and give up on purpose: a refused write means a note is told again next start | left (hits since the second reader; giving up is the meant outcome) |

## Result and lead
Result: two hook sites retry, with tests that fail on the old code and on 6 mutants each, and on a wait longer than
0.1 s a nap or 6 s in all, on Linux. Result: wintraps no longer passes a loop over files, a single try, a try that
only re-raises or a try that catches the wrong error, and it says which hits are in hooks.
Lead: that it holds on Windows. Not run there; the PermissionError is simulated. Lead: unlink. 93 lines in 61 files
call unlink, os.remove or os.unlink (`grep -rn "\.unlink(\|os\.remove(\|os\.unlink(" loadout workshop/bench
--include=*.py`, selftest lines included); Windows refuses deleting a file another process has open. Not sorted by
whether two processes can meet; most delete lock files that no one holds open.

## Weakest point
"In a hook" is read per file, not per call path. memory_decay.py is tagged because its usage lines name its
PostToolUse hook, while its two hits are in commands a person runs. A rename in a hook's helper module, whose own
docstring names no event, is not tagged. The "can two meet" column is read from the code, not from a race seen.

## Next decider
Run the two selftests and a real race on Windows: two parallel Reads of the same file with trim.diff installed, and a
session start with graphify.base and memory.graph both installed, 20 times each, counting PermissionErrors in the hook
error output before and after this commit.

## Not verified
- Windows itself; every PermissionError here is simulated.
- That two parallel Reads with the same key happen in real sessions (no transcript count made).
- The real wait: 100 tries of 0.05 s is about 5 s, with sleep stubbed in the tests (the stub now bounds it: each nap
  at most 0.1 s, at most 6 s in all).
- A loop over files whose try skips a held file (`except PermissionError: continue`) passes wintraps as a retry.
- The 93 unlink lines; and renames written through a variable holding os.replace, which the ast rule cannot see.
- That changelog.replace could be shared: not tried, as it would mean one piece importing another.

## Second reader
A skeptic reviewed the first commit (7feb54c6). Each finding was reproduced with its own command before any change.

1. **wintraps passed a try that only re-raises, or swallows once, as a guarded rename; the selftest planted that as the
   safe form.** Reproduced: `except: raise`, `except OSError: raise` and one `try`/`except PermissionError: pass` with
   no loop each gave `[]`. Fixed: `in_retry` now needs a try inside a loop of the same function, with a handler that
   has no top-level raise, return or break (`retries()`). The planted safe form is now graph_fresh's retry loop; the
   three forms above are planted examples that must fire, with a rename in `finally:` and a try in a loop's `else:`.
   The repro command now gives 1 hit. The repo count went from 12 hits (3 in hook files) to 18 (8).
2. **Neither retry selftest bounded the wait.** Reproduced: sleep 0.5 s in trim_diff.py and sleep 5 s in
   memory_links.py both passed. Fixed: in the always-refused case each test now resets its sleep record and fails when
   a nap is over 0.1 s or all naps are over 6 s. Both mutants now FAIL.
3. **The hook-label tests missed SessionStart, the 6-line window and finally/else.** Reproduced: all three mutants
   passed. Fixed: a planted docstring with `SessionStart` on its line 4 must be labelled; a rename in `finally:` after
   `except OSError` must fire; the repo scan must hold at least one hook-labelled hit. All three mutants now FAIL; with
   the window cut to 2 lines the repo scan prints 0 hook hits and the selftest says so.

Mutants still passing (not among the findings, left as leads): the retry catching OSError instead of PermissionError
(both files; it still retries and still raises the last refusal), and trim.diff swallowing FileNotFoundError.
