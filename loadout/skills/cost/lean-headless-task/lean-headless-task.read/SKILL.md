---
name: lean-headless-task-read
description: Runs one lookup or count as a lean headless haiku session with file reading and search, printing answer and cost. Use when asked 'where is it', 'how many' or what a file says and a full session costs more. Spends tokens; say so first.
---

# Lean headless task (read)

The same lean run as `lean-headless-task-haiku`, with four tools allowed: shell, reading files, search and file
listing. Use it when the answer is in the files. The task text must give the paths.

## Steps

1. Say in the chat that this spends tokens, and what the task is. Go ahead if the owner asked for it.
2. Write the task with the paths it needs, and the shape of the answer (a number, a path, a quote).
3. Run it:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/run/run.lean/leanp.py --read --cost "<the task>"
   ```
4. Read the answer and its cost from the error output (`[leanp <dollars> <turns> turns]`).
5. Check at least one part of the answer yourself, with a search of the named file. A quote from the file must
   match the file exactly.
6. To keep a log of runs, set `LEANP_LOG` to a file path before the run. Add the run to the lead's total yourself.

## Report

```
TASK:    <one line>
answer:  <the answer>
cost:    $<amount> over <turns> turns (haiku, read tools), about
checked: <the part you checked, and the file>
```

## Rules

- Name the paths in the task. A task that must search the whole repo is a job for the full session.
- Never put a secret in the task text; it is sent to the model.

## When

Run one small lookup or count as a headless haiku session that may also read files, search and list files, with the lean stack, and print its answer with its cost. Use when the task needs a repo's files to answer (where something is, how many, what a file says), and a full session would cost more. Spends tokens, so say so first.
