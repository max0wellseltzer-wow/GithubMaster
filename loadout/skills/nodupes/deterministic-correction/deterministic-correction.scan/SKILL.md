---
name: deterministic-correction-scan
description: Searches the repo for a mistake the owner corrected twice and lists each match. Use when a correction repeats, on 'don't do that again', or before turning a rule into a check. Reads only.
---

# Deterministic correction (scan)

A repeated correction is better as a check in code than as one more line in a rules file: a check does not forget.
Before a check is written, see where the mistake already lives. This scan does that search and changes nothing.

## Steps

1. Write the correction as a pattern, and say in one line why it is banned. For example: the owner said
   "never use eval on user input" twice. Pattern `\beval\(`, why "eval on input is banned".
   Keep the pattern narrow. A pattern that needs judgement to read is not a check: say so and stop.
2. Scan the repo for it. Use `--glob` for the file type, for example `*.py`:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/nodupes/deterministic-correction/correction_check.py <repo> --scan '<pattern>' --glob '<glob>' --why "<why>"
   ```
   `no match` means the mistake is not in the files now. Exit 1 means there are matches.
3. Read each match. Note the ones that are the mistake and the ones that are allowed (a test that checks the rule,
   a comment that quotes it).
4. Report in this shape:
   ```
   CORRECTION SCAN: /<pattern>/ in <glob>
   why:     <why>
   matches: <count> (<real> real, <allowed> allowed)
   <path>:<line>: <text>
   next:    write the check (deterministic-correction-gate) | the pattern is too loose, narrow it | none found
   ```

## Rules

- Read only. The scan never edits a file. Fixing the matches is the owner's call.
- A pattern that matches allowed uses has to be narrowed before a check is written; say how.
- The check goes into the gate only after the owner says yes (`deterministic-correction-gate`).

## When

When the owner corrects the same mistake twice, test how often the mistake is already in the repo - a banned pattern searched across the files, with each match listed. Use when a correction repeats, when the owner says "don't do that again", or before turning a rule into a check. Reads only; writes nothing.
