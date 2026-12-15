<!-- rank 17; operator reassortment (L3); generation 1; parents: idea:HARNESS_COMPENDIUM_1 x skill:mutation-forge; roots: idea:HARNESS_COMPENDIUM_1, skill:mutation-forge; fitness 0.3062 = novelty 0.697 x heredity 0.371 x (0.6 + density 0.431) x (1 + outcross 0.15) -->
# fon
# THE HARNESS COMPENDIUM
*Every harness from this collaboration, in one document — final versions, layering intact.
Use it whole (paste this entire file to a fresh AI) or split it (each Part is self-contained
and separable at its ===== PART ===== divider). Built for working with any capable AI on
mathematics: steering a search, auditing a corpus, staying on goal, and measuring whether the
honesty layer actually holds.*
## THE SYSTEM IN ONE VIEW
Four working layers plus one measuring instrument:

| Part | Harness | Role | When it runs |
|---|---|---|---|
| 1 | BOOT SHEET | The loader: paste order, layering, ambition dial | First message of every session |
| 2 | GOAL-DRIFT DETECTOR | OUTER wrapper: is this still the right work? | Every turn (1-word tag); alarms on drift |
| 3 | MATH DISCOVERY HARNESS | INNER engine A: find new math (steering + two gates) | Object-turns when hunting new results |
# BOOT SHEET — how to start a mathematical discovery session with a fresh AI
*For the human: this is your instruction card AND the first thing you paste. Send this file as
message 1, then the two harness files in the order below. Three pastes total; then work begins.*
## THE PASTE ORDER (do this at every fresh session)
  MESSAGE 1: this boot sheet.
  MESSAGE 2: GOAL_DRIFT_DETECTOR.md   — the OUTER layer. Wraps the whole session.
  MESSAGE 3: MATH_DISCOVERY_HARNESS.md — the INNER engine. Governs the actual math work.
  MESSAGE 4: your goal, in one object-level sentence (the drift detector will demand it anyway) —
  plus, optionally, your AMBITION DIAL: how much of the budget goes to priced big-game attempts at
  famous/crowded problems vs. off-road hunting (harness rule S8 uses this; if you say nothing, it
  defaults to mostly off-road). Your ambition is a goal-level choice — state it, don't let a rule
## The tool (ships with this skill)

`mutate_forge.py` - pure stdlib, deterministic, selftest 5/5:

```
from mutate_forge import evolve
r = evolve(x0, fitness, steps=400, sigma=0.3, seed=0, holdout=holdout_fitness)
