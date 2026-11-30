---
name: command-tour
description: Usability tour of a command-line tool - run dozens of real invocations of its CLI against the real data in one recorded pass (fun asks, every flag, typos, empty and huge inputs), log each friction a person would hit - a confusing message, a slow command, a crash, a wrong default - and turn each into a fixed function. Use when Max says "test some fun commands out", "try many dozens of commands", "see what breaks", "develop specific functions from there", or after landing a new CLI feature, before declaring it done, and when an old tour still passes after the tool gained commands or flags (documented vs toured coverage check).
---

# command-tour

A tour finds what unit tests cannot: the combination nobody wrote a test for, the message a person actually sees, the
time a command really takes on this PC. The 2026-10-11 tour (29 commands) found 8 defects in 40 minutes that 300 green
tests had not, and the follow-up tour of one new feature found a crash the tests missed.

## The pass
1. **List the surface.** `python -m <pkg>.<tool> --help` for every tool; note every flag. Add the other session's new commands
   (`git log --oneline -10` in the project).
2. **Write the tour as a file** (`references/tour_example.py`): a list of `(name, command)` rows, run one after another with a
   timeout, recording exit code, seconds, line count, head and tail of the output, and the full log per command. Use POSIX
   paths in the command strings (`C:/Users/...`) - backslashes die in `shlex`. Run it in the background; read the summary.
3. **Four kinds of rows, every time:**
   - FUN: the questions Max would actually ask, with the real saved layouts and screens.
   - EVERY OPTION: each named question, each universe, each source, `--json`, `--doubt`, crossed with the new feature.
   - EDGE: an impossible condition, a condition true for everything, a window longer than the history, an empty result.
   - REFUSAL: a typo in a column, a missing file, a missing cache, an unknown name, an operator the tool does not offer.
4. **Read every log, not only the exit codes.** Friction is not always a failure: a 13-line traceback for a typo, a silent
   "0 hits" for a missing cache, a 288 s wait that ends in nothing, a p-value printed as significant when it was the floor.
5. **One friction, one function, one test.** Write the test first and see it fail for THAT reason (plant-the-bug), then the fix.
   Typical functions the tour produced: one-line `REFUSED` with did-you-mean (exit 2); refuse before the slow read; split a
   count into its reasons; a named verdict where a bare number was printed; a safe default (median for percent changes).
6. **Re-tour the new code** (the same file, new rows for the new flags). A feature is not done until its own tour is clean.
7. **Keep the tour.** Commit the script and the logs under `receipts/<date>_<session>/tour/` (small text only).

## Rules
- Real data, read-only. Never a tour row that writes to the shared cache or sends an order.
- A tour that only passes is suspect: include rows that MUST be refused and check they are.
- Time every row; a command over 60 s is a finding even when it is correct.
- Record what the tour did NOT cover (flags added after it, commands that need keys).
- A tour compares SIBLINGS: the same flag (`--only`, `--universe`, `--json`) on every command of the family. The 2026-10-11
  round-2 tour found `--only` on layouts but not on replay this way.
- After a speed change, tour the SAME rows before and after and compare each answer's fingerprint (the report without its
  timing fields): a speedup that changes an answer is a bug. Time in CPU seconds (min of N), not wall clock, on a shared PC.

`references/tour_example.py` takes `--screener DIR` (or `$TOUR_SCREENER_DIR`; default: tv-screener under the git root of
the current directory) and `--selftest` (checks the runner on synthetic commands in a temp dir).

## Coverage check: documented vs toured
A tour goes stale quietly: the tool gains flags, the tour still exits 0. Before trusting a green tour, compare what
`--help` documents with what the rows use:
```
python -m screener.layouts --help > layouts_help.txt          # one file per command, from the project folder
python references/tour_example.py --coverage layouts_help.txt # exit 1 + the list when a documented flag is never toured
```
Real run 2026-10-24 on tv-screener's layouts help: `never toured ['--rank', '--profile', '--source', '--universe',
'--screens']`. In your own tour script, copy `flags_in_help()` and `untoured(documented, cmds, exempt=...)` into the
selftest so a stale tour FAILS; exempt only what must not run in a tour (writes real files), with the reason.

## Scars
- 2026-10-22 (session cd78402b, L5368/L5392): skill-maestro's selfcheck/tour.py still exited 0 while every `score` row
  now met the triage first, so it no longer tested what it claimed. A documented-vs-toured check added to its selftest
  failed at once: "51 tours, 29 documented commands; never toured: ['breed', 'builtins', 'eval', 'lexical', 'ponder']".
