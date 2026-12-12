---
name: price-before-task
description: Before a task starts, show what similar tasks cost in this repo's past sessions, matched by the words of the task's first prompt. Use when someone asks what a task will cost, before a big task, or to compare a new task with earlier ones.
---

# Price before task

Past sessions say what tasks like this one cost. The tool matches the prompt's words (four letters or more, common
words left out) against each earlier session's first prompt and prints what those sessions cost. It reads only.

## Steps

1. Take the task's prompt as it was asked, in quotes:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/budget/budget.price/price_tag.py "<the task prompt>"
   ```
2. Read the matching sessions and what each cost. The tool prints nothing when no session matches.
3. If nothing matched, say so. Do not make up a price from the size of the task.
4. If several matched, give the range and the median of their costs, in plain words.

## Report

```
TASK:    <the prompt, shortened>
similar: <n> past sessions; <cost range>, about
closest: <the session that matched best, and its cost>
note:    <how close the wording was, or none matched>
```

## Rules

- The price is what earlier sessions cost in this repo, not a quote. Say "about".
- Never price a task with no matches. Say "no comparison".
