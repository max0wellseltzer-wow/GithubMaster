---
name: drill-mode
description: "Seven economy rules for the rest of a task: batched calls, short output, narrow checks, delegated reading. Use when the user says 'drill', 'be lean' or 'stop wasting calls', or a task is large."
---

# Drill mode

Most wasted effort is small and repeated: one call per file, output printed again, the full test suite run
after each edit. Drill mode is seven rules, kept in mind for the whole task.

## The seven rules

1. Batch: put independent commands in one step, not in a chain of steps.
2. Do not print again what is already in the conversation.
3. Narrow check while you work (one test, one file). Run the full suite once, at the end.
4. Find before reading: search with `grep -n` first, then open about 40 lines around each hit. Never a whole big file.
5. Plan every edit first (a list of files and changes), then make them in as few steps as you can.
6. Between steps, say nothing but what the next step needs. When done, one line.
7. Reading more than two files goes to a helper, which returns at most ten lines.

## Steps

1. Say once: "Drill mode on: seven rules." Name any rule the task cannot follow and why.
2. Before each step, check it against rules 1, 2 and 3.
3. Before the first edit, write the edit list (rule 5). Then make the edits in one or two steps.
4. At the end, run the one full check (rule 3). Report in one line: `DONE: <result>, <checks run>`.

## Rules

- These rules change how you work, not what the user gets. A check is never skipped to save a step.
- If a rule blocks the result the user asked for, stop and say which rule and why.

## When

Work in drill mode for the rest of a task - seven economy rules that keep tool calls batched, output short, checks narrow and reading delegated. Use when a task is large, when token use is a concern, or when the user says "drill", "be lean", or "stop wasting calls". Applies to every step after it is named.
