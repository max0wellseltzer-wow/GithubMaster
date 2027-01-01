---
name: premise-check
description: Checks a task's premise still holds before working it, and skips it with evidence if not. Use when asked "is this still true", at each item of a mined list, or for a task from an earlier session.
---

# Premise check: is this task still true?

Task lists age fast. On 2026-12-15 a whole group of three tasks was false when the helper looked: "apps/vscode has
no code" (it had extension.js, src/ and 33 passing tests), "the desktop README lacks the libraries" (line 25 had
them), "add desktop tests" (30 existed). The helper checked, skipped all three, changed nothing: the right result.

## For each task

1. Write the premise as one checkable sentence: "X is missing from F", "command C fails", "C takes over 5 s".
2. Check it the cheapest way: `ls`, `grep -n`, the command itself, `git log -1 -- F` (did someone fix it today?).
3. Holds: do the task (prove red first). Does not hold: skip it, and report

```
SKIPPED <n>: premise "<sentence>" is false: <command> -> <the line that shows it>
```

4. Half holds (part done already): do only the missing part, and say which part was there.

## Also check

- An open PR or a branch pushed in the last hours that does the same (`git log origin/<base> -5 -- F`, PR titles).
- The number in the task: re-measure it; a "5.2 s" or "11/12" from a note often does not reproduce.

A skip with evidence is a finished task. A change made on a false premise is a new bug.

## When

Before working a task from a list, a note or a handoff, check in one or two commands that its premise still holds (the bug still happens, the file still lacks the thing, the number is still that number), and skip it with the evidence if not. Use at the start of every item in a mined task list, or any task written by an earlier session.
