---
name: helper-brief-brief
description: Writes the brief for one helper that takes one subtree and returns one folded card, so the lead never reads its work. Use when a task splits into a part a helper can do alone, or a big folder must be handed out. Asks first.
---

# Helper brief (brief)

A lead that reads a helper's whole work pays for all of it. The helper gets one subtree of the repo's card map and
the task, and writes its full report to a file. The lead reads only the card that comes back. This writes the brief.

## Steps

1. Make sure the card map exists. If the repo has none, build it first (it reads the graph file and takes seconds):
   ```bash
   python -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py build .
   ```
2. Pick the card id of the subtree. Find it from the root card, and open it to check:
   ```bash
   python -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py root .
   python -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py open <card id> .
   ```
3. Write the task in plain words, with the one thing the helper must return.
4. Show the user the card id, the helper name, and the task. Ask: "Write this helper brief? (yes or no)". Stop and wait for yes.
5. On yes, write it. The brief goes to `scratch/briefs/<name>.md` in the repo:
   ```bash
   python -S -B {{GHM}}/loadout/kits/find/fractal/fractal.herdr/fractal_helper.py brief <card id> "<task>" . --name <name>
   ```
   It prints the brief path, its size, the start line and the fold step. Do not read the brief itself.
6. Give the report in this shape:

```
HELPER BRIEF (written)
card:    <card id>
name:    <name>
brief:   <path, bytes>
start:   <the start line it printed, or none>
fold:    <the fold step to run when the helper ends>
```

## Rules

- Ask before the write. A brief sends work to another session.
- The lead does not read the brief or the helper's full report. Only the folded card comes back.
- The start line names a helper tool. Run it only if the user has that tool and agrees.

## When

Write the brief for one helper that gets one subtree of the repo and returns one folded card, so the lead never reads the helper's work. Use when a task splits into a part a helper can do alone, or when a big folder must be handed out. Asks before it writes.
