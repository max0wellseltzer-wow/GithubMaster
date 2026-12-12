---
name: vacuous-success-audit
description: Catch success claimed on nothing - a CLI, check, test or step that exits 0, prints OK or writes "done" after doing no work. Runs any command on an empty dir, a missing path and a 0-byte file and demands a non-zero exit or an honest word (NOTHING / EMPTY / UNDERPOWERED); and scans code for the shapes behind 13 errata - `if not f()` where f only returns dicts, tests that never read returncode or is_error, tests with no assert, writers that say OK without checking size. Use this whenever a new CLI subcommand, check, chain step or smoke test is about to be registered, when a verdict says PASS/OK and you have not seen it fail, after a "green" that looks too easy, and as a sweep when Max asks "can this ever say no?".
---
# vacuous-success-audit

## The problem
A check that cannot say no is worse than no check: it hands out a false verdict on money research. The errata hold
13 of them in 4 projects (mined 2026-10-16, layer 4 #47):
- tv-screener E57: the live verify compared nothing and exited 0. E64: `analyse` exited 0 after failing.
  E41: a 0-byte file sat in a chain whose every step reported OK. E54: the first seal had as_of "" and 0 hits.
  E18: the forbid-only side PASSES every quiet symbol.
- tv-forge E1: `if not check_grant(...)` on a function that returned a dict - every actor passed the grant check.
  E27: the MCP smoke test never read `is_error`. E34: a dial that no code reads.
- tv-harvest E9 ("three silences"); tv-lens E12 (a delisted list that can never be non-empty), E15.
Each one was found late, by a review session, hours after it shipped. code-kaleidoscope's `hollow` lens catches
one static shape (always returns the same success value and swallows exceptions); this skill adds the dynamic run
on empty inputs and four more static shapes.

## Procedure
1. Before registering a new CLI subcommand or check, run it on the empty fixtures (`run` below). Every row must be
   HONEST: a non-zero exit, or an output naming the emptiness. A VACUOUS row is a bug until the code says
   NOTHING / EMPTY / UNDERPOWERED or exits non-zero.
2. Scan the package and its tests (`scan`). Read every finding at its line and call it REAL or FALSE ALARM, in plain
   words. A finding is a place to look, never a verdict.
3. For each REAL one: write the test that runs it on the empty input and asserts the honest word or exit code
   (red first), then fix. Plant the bug back once to see the new test go red (plant-the-bug).
4. When one instance is real, sweep its siblings (the same CLI's other subcommands, the same helper's callers).

## The tool
```
python vacuous.py run --cmd "python -m screener analyse {path}"     # {path} = empty dir / missing / 0-byte file / dir of 0-byte
python vacuous.py scan tv-forge/forge tv-forge/tests                # V-DICT-TRUTH, V-RC-UNREAD, V-ERR-UNREAD, V-NO-ASSERT, V-OK-UNSIZED
python vacuous.py scan PATH --json
python vacuous.py --selftest                                        # 10 PASS lines, SELFTEST PASS, exit 0
```
`run` prints one row per fixture (`zero-byte-file  VACUOUS(exit 0, silent)  0 of 0 number(s) found ...`) and
`VERDICT: HONEST|VACUOUS (n of 4 ...)`; exit 1 if any row is VACUOUS. `scan` exits 1 when it finds anything.

## First real runs (2026-10-16, read-only)
- `run` on scar-to-rule's scars.py: HONEST on all 4 ("no errata entries found", exit 1).
- `run` on numbers-pass's numbers_check.py: VACUOUS on a 0-byte draft - "0 of 0 number(s) found", exit 0. An empty
  draft passes the numbers pass. Small, but exactly the shape: worth an EMPTY word.
- `scan` on tv-forge, tv-screener, tv-core (code + tests): 4 findings. test_f9_echoes.py:14 has no assert (a
  "must not raise" test - FALSE ALARM by intent; it can only fail by raising, which is what it tests). Three tv-forge `__main__.py` writers print WRITTEN / wrote without a size check: to read.
  The first draft flagged `capability.cell()` as a dict-truth bug because `exam.cell()` (a method) returns dicts;
  the scanner now resolves `mod.f()` to mod.py and `self.f()` to methods, and that false alarm is gone.

## Proof the selftest can fail
Planted 6, caught 6 (judge treats exit 0 as honest; the honest-word regex loses NOTHING; the dict-only detector
always False; the no-assert rule switched off; the check-less subprocess rule switched off; the size check dropped).

Pairs with code-kaleidoscope (hollow lens), plant-the-bug, self-attacking-referee (a judge measuring its own
false-alarm rate), command-tour (run every option on real data) and test-a-condition.
