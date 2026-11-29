---
name: numbers-pass
description: Check that every number in a draft report, commit message or ledger line appears in the command output or receipt it came from, before it goes out - scripts/numbers_check.py lists each number with no evidence, and scripts/commit_msg_numbers.py does the same pass at commit time against saved check output or tests.json (as a commit-msg hook, not installed). Use this whenever a report to Max carries counts, percentages, timings or dates, whenever a commit message quotes a test or bug count, and when a number in a draft came from memory rather than a file. Not for numbers Claude itself proposed as goals or pass marks, which need a (proposed) tag rather than evidence (use proposed-numbers), and not for the whole end-of-task DONE / RUNNING / BLOCKED ledger (use receipt-report).
---

# numbers-pass

The SPARK discipline Max adopted asks for a "numbers pass" before anything is sent; it used to be done by eye. On
2026-10-12 a commit message said "26 tests" when pytest had collected 19, and an earlier report gave "~3,600 liquid
stocks" when the table had 6,075. Both numbers came from memory. A script now does the pass.

## Use
1. Save the evidence as you work: tee each command's summary to a file in the job's tmp folder, or keep the receipt.
2. Draft the report or commit message into a file.
3. ```
   python ~/.claude/skills/numbers-pass/scripts/numbers_check.py draft.md out1.txt out2.txt [--ignore-dates] [--min-digits 1]
   ```
   Every number in the draft with at least two digits (dates included) must appear as a whole token in some evidence
   file; `12,224` matches `12224`, `97.9%` matches `97.9`, `3.0x` matches `3`. Exit 1 lists each unsupported one.
4. For each listed number: find its real source and correct it, or mark it plainly ("estimate", "from memory,
   unverified"). Then send.

## What it cannot do
It shows that a number exists in the evidence, not that it means what the sentence says: "50 gaps" would pass if the
evidence said "50" about something else. Read the found numbers too, especially counts that look round.
Tests: `scripts/test_numbers_check.py` (5 tests including the real 26-vs-19 case; 9 of 9 planted bugs caught).
Selftest: `python scripts/numbers_check.py --selftest` (7 hermetic PASS/FAIL checks, exit 0 = all pass).

Append to C:\Users\Max\.claude\skills\numbers-pass\SKILL.md (candidate #51, commit-msg-numbers hook; COVERED by
numbers-pass but still missed, because it is a manual step at the moment of committing).
Tool: copy numbers-pass__commit_msg_numbers.py to C:\Users\Max\.claude\skills\numbers-pass\scripts\commit_msg_numbers.py
----------------------------------------------------------------------------------------------------------------------

## The numbers pass at the moment of committing: a commit-msg hook (added 2026-10-16)
This skill names commit messages, yet five wrong counts were committed after it existed, and commits are never
rewritten here, so each became a permanent erratum: tv-blend E1 twice in one day ("112 registered", truth 104,
then 111), tv-screener E76 ("26 tests": 19 collected), E69 ("14/14 planted bugs killed": false), tv-desk E6
("18 of 19": 15 of 16 distinct), tv-forge E60. A by-hand step at commit time gets skipped; a hook does not.
```
python commit_msg_numbers.py save check.log pytest.txt          # the check's own output -> <git-dir>/numbers_evidence/
python commit_msg_numbers.py msg.txt --tests-json tests.json    # by hand; exit 2 lists each unsupported number
python commit_msg_numbers.py --selftest                         # 11 PASS lines; the last two drive a real hook in a temp repo
```
Every number with 2+ digits in the message must appear as a whole token in the saved evidence (or equal the
tests.json entry count). Skipped: comment lines, trailers (Co-Authored-By: ... Opus 5.5), ids (E36, D62, #41),
shas, dates (`--dates` to check them), and numbers marked "~30", "about 30", "30 (estimate)". A message with numbers
and no saved evidence is refused: save the output, or mark the number an estimate.
Hook, NOT installed (Max's call): `.git/hooks/commit-msg` containing
`python "C:/Users/Max/.claude/skills/numbers-pass/scripts/commit_msg_numbers.py" "$1"`.
Scale (2026-10-16, read-only): of the last 50 commit messages, 31 in the root repo and 26 in tv-screener carry at
least one 2+-digit number (149 and 112 numbers): each one is a chance for the next E76.
Planted 5, caught 5 (trailers checked; no evidence passes; substring match; tests.json count dropped; estimate
markers ignored).
