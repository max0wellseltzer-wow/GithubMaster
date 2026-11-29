---
name: life-stage
description: Classifies an idea or plan as egg, larva, pupa or adult from counted maturity markers (speculation, drafts, tests, live use) and lists the markers it lacks to reach the next stage. Use this whenever Max asks how far along an idea really is or whether a lane is ready to ship. Pairs with built-not-wired, lindy, metamorphose and pov-core.
---

# life-stage

A **time** lens: it reads an idea by its maturity instead of its content. Each stage (egg, larva, pupa, adult) has four named checkpoints, such as speculation, code, tests, validation, live use or a track record. A stage counts as reached at 2 of 4. The lens names the evidence word for each checkpoint, what is missing to reach the next stage, and any SKIPPED stage, for example "live" with no test or validation marker.

## The tool (ships with this skill)

`life_stage.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python life_stage.py lane_note.md
python life_stage.py --selftest
```
```
from life_stage import apply, checkpoints   # checkpoints(text) -> {stage: {checkpoint: evidence or None}}
```
Example: `[life-stage] (text) stage PUPA; next adult lacks 4 checkpoint(s); SKIPPED larva`

## Uses and limits

- Use it on a lane note, a venture card or a plan before saying it is ready. A SKIPPED stage is the main warning.
- It counts words, not facts. "passes its selftest" counts as a test even if nothing ran. built-not-wired and receipt-report check what really runs.
- Negation is not parsed, so "no backtest yet" still hits validation. Paper-only for trading ideas.
