---
name: piece-pick
description: Turn "I want X" into the 3 best GHM pieces for it, each with its bench standing (RECEIPT, COSTS, never run) and its install line. Use before building a piece or when asked which piece does X.
---

# piece-pick

Run in one message (`<words>`: 2-4 words of the job):

```bash
grep -iE "<w1>|<w2>" {{GHM}}/workshop/maps/PIECES.md | cut -c1-200 | head -15
graphify query "<words>" --budget 600          # run inside {{GHM}}; skip if the graph is missing
python -B {{GHM}}/workshop/bench/receiptsGHM.py | grep -iE "<w1>|<w2>" | cut -c1-160
```

Pick at most 3, ranked RECEIPT > in a stack > benched > never run. One row each:
`piece path | what it does (PIECES.md) | standing | in stacks | python {{GHM}}/loadout/<path>/install.py <repo>`.
Nothing fits? Say so and point to skill-dupe-check / `makeGHM.py` before anyone builds one.
