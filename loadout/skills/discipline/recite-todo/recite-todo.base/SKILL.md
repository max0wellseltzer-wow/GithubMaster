---
name: recite-todo
description: Keeps the task checklist in a todo file, rewritten after each item. Use for five or more steps or long sessions, or when the user says 'keep a todo' or 'don't lose track'. Asks before creating it.
---

# Recite the to-do

In a long session the first goal fades under the newer lines. Rewriting the checklist at each step puts the
open items back in front, at the end of the context, where they are read first.

## Steps

1. Write the checklist for the task: one line per step, in order, each starting with `[ ]`.
2. Ask: "Create `todo.md` in <folder> with these steps?" Create it only after a yes.
3. After each finished step, rewrite the whole file: the finished step as `[x]`, the open steps below it. The yes
   in step 2 covers these rewrites of this one file. Tell the user in one line that it was updated.
4. Before starting a step, read the file. Do the first `[ ]` step, not a step you think is done.
5. When every line is `[x]`, ask: "Delete `todo.md` now?" Delete only after a yes.

## Shape

```
[x] step one, done
[x] step two, done
[ ] step three  <- now
[ ] step four
```

## Rules

- Rewrite the file; do not append to it, so it never has two versions of one step.
- A step is ticked only when its check has passed, not when it was started.
- The file holds the task's steps only. Notes go in the reply, not in the file.

## When

Keep the task's checklist in a todo file and rewrite it after every finished item, so the last lines always say what is left and a long session does not repeat or drop steps. Use for any task with five or more steps, for long sessions, or when the user says "keep a todo" or "don't lose track". Asks before creating the file.
