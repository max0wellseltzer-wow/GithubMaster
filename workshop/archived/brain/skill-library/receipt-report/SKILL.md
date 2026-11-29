---
name: receipt-report
description: Files are ground truth, never memory - how to write the final report to Max after a long working session - answer first, one ledger of DONE / RUNNING / BLOCKED / NOT STARTED, every number tied to a receipt. Use at the end of any multi-step task or when Max asks "are you done?" - building it from the record first (open items from the ledger, re-checked against git and files, every number from command output, never memory) for any "done"/"status"/"what's left" report, commit messages with counts, and when Max says "we have more still open than that".
---

# receipt-report

Max reads results, not ceremony, and asked repeatedly to be sure everything is finished. A ledger answers that without argument.

1. **First line = the honest answer** ("Not done: X is still running") or "Done" if it is. No thanks, no recap.
2. **Ledger table:** item | state | proof. States are exactly DONE (with a commit id or test count), RUNNING (with how to see it:
   `python tools/jobs.py`), BLOCKED (on whom), NOT STARTED. A line with no state word is not allowed.
3. **Numbers:** a measured number cites a receipt (`tools/receipt.py`) or a commit; an estimate is labelled "estimate" and
   gives the basis. The sourced fee is 0.80% per side (D75), not the 0.40% I once wrote from memory.
4. **Four looks before claiming done:** Max's messages, the mailbox and branches, git and tests, running jobs. Print what each
   look found, even when it found nothing.
5. **What I did not run** is part of the report (for example "full check not run").
6. **Hand-off list last:** what only Max can do, one line each, with the exact command or click path.
7. Keep it under one screen. Details go in a dated file in the repo and the report links the path.

## The tool (ships with this skill)
```
python ~/.claude/skills/receipt-report/receipt_ledger.py report.json   # renders the report, then PROBLEMS
python ~/.claude/skills/receipt-report/receipt_ledger.py --selftest
# library: from receipt_ledger import render, lint
```
It computes the first line from the states ("Done" only if every item is DONE), renders the item | state | proof table,
and flags: a state word outside DONE / RUNNING / BLOCKED / NOT STARTED, a DONE with no receipt (commit id, test count,
receipt or file), a RUNNING with no way to see it, a BLOCKED naming no one, a missing look of the four, an empty NOT RUN,
and a report over one screen (40 lines).

## Build it from the record first (merged from open-ledger-first)

Scars 2026-10-12: Max had to say "we have more still open then that" (open list written from recollection), and a commit said "26 tests" when the file had 19. Same mistake: reporting from the head instead of the record. Before step 1 above:
1. **Pull the open lines:** `python ~/.claude/skills/receipt-report/open_items.py C:\Autotrade` (newest SESSION_LEDGER; `--all` for every one), plus `momentum`'s packet commitments and running task ids.
2. **Re-check each** against git log/status, the file on disk, the task output. Mark DONE (evidence) / PARTLY / NOT DONE / BLOCKED (on whom). The ledger is a lead, not a fact.
3. **Write the report from that list** - nothing open omitted because it is awkward - then **update the ledger** so the next report starts from the truth.

Every count in a report or commit message is copied from a command run after the last change (`pytest --collect-only -q | tail -1`, `git diff --stat`, the tool's summary line). A number found wrong after publishing is said plainly and recorded (errata or ledger).

`open_items.py` is a lens over free-form ledgers: whole sections whose heading says open/queue/next/blocked/waiting, plus lines anywhere marked NOT DONE, PARTLY, BLOCKED, STILL OPEN, waiting on, not yet, `- [ ]`, TODO; a DONE line without an open marker is dropped. It can include a closed line or miss an oddly worded one - step 2 exists for that. Tests: `test_open_items.py` (3 tests, 7 of 7 planted bugs caught via `open_items.py.mutants.json`). Selftest: `python open_items.py --selftest` (hermetic).
