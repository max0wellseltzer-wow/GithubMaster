---
name: helper-brief-fold
description: Fold a helper's full report into one card of a few hundred bytes for its lead to read. Use when a helper has ended and its report file is long, or when a report must fit a small budget. Reads only; prints the folded card.
---

# Helper brief (fold)

A helper's report can be long. The lead needs only the card: what was found, what was changed, and what is open.
This cuts the report to one card under a byte budget, without a model, so the lead's context stays small.

## Steps

1. Find the report file the helper wrote, normally `scratch/reports/<name>.md`. If it is missing, the helper wrote
   none: read its last lines with its own tool, and say so. Do not invent a report.
2. Fold it, with the budget in bytes (the default is the fractal cap):
   ```bash
   python -S -B {{GHM}}/loadout/kits/find/fractal/fractal.herdr/fractal_helper.py fold scratch/reports/<name>.md --budget 1200
   ```
3. Read the card it prints. It is the only part the lead should carry forward.
4. Give the report in this shape:

```
HELPER CARD (folded)
report:  <path, bytes before>
card:    <bytes after, under budget>
found:   <the main finding, from the card>
open:    <what the card says is left>
```

## Rules

- Read only. The full report stays in its file; never paste it whole into the lead's context.
- If a point matters and the card cut it, say the full report has it and give the path.
