---
name: lean-headless-task-haiku
description: Runs one small task as a lean headless haiku session (shell only) and prints answer and cost. Use when a shell job or short check needs no full session, or you want a cheap second answer or per-task cost. Spends tokens; say so first.
---

# Lean headless task (haiku)

Starts one headless session on the small model with only the shell tool, no skills and low effort. It runs the task and prints the answer; `--cost` adds the dollars to the error output.

## Steps

1. Say in the chat that this spends tokens, and what the task is. Go ahead if the owner asked for it.
2. Write the task as one self-contained request. It must name the paths and say what the answer looks like.
3. Run it:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/run/run.lean/leanp.py --cost "<the task>"
   ```
   The answer is printed. The cost is on the error output as `[leanp <dollars> <turns> turns]`.
4. To keep a log of each run (dollars and turns), set `LEANP_LOG` to a file path before the run. The lead
   session's own bill does not include this run, so add it yourself when reporting the total.
5. Check the answer against the task. The helper session can be wrong; say what you checked.

## Report

```
TASK:    <one line>
answer:  <the answer as printed>
cost:    $<amount> over <turns> turns (haiku, lean stack), about
checked: <what you checked the answer against>
```

## Rules

- Shell only. For a task that must read files, use `lean-headless-task-read`.
- Never put a secret in the task text; it is sent to the model.

## When

Run one small task as a headless haiku session with the lean stack (shell only, no skills, low effort) and print its answer with its cost. Use when the task is a shell job or short check that does not need the full session, or when a cheap second answer or a per-task cost figure is wanted. Spends tokens, so say so first.
