# How an idea in the brain reproduces (experimental, 2026-10-27)

A seed is one file in `ideas/`. `pulse.ps1` calls it RIPE after 14 days without a change. A ripe seed has four
ways to go. Each one leaves a line in `_lineage.md` that names its parents.

| way | what happens | where the child lands |
|---|---|---|
| bud | the idea proved itself, so it grows into something Autotrade uses | a skill in ~/.claude/skills (mirrored to .claude/skills), a plan card, or a rule proposal for Max to approve |
| cross | two seeds combine into a new one, never as an average: take the goal of one and the hardest limit of the other | a new seed in `ideas/` with both parents named |
| clone | the idea is kept unchanged as the ground for later variations | `_archive/`, with a dated name |
| compost | the idea did not hold up; what it taught is kept, the idea itself goes | one line in `_decisions.md`, then the file moves to `_archive/` |

The crossing words come from the cross-breed skill (`skill_soup.py`). Its own try on this brain bred
`expemory = memory x experiment [symbiogenesis]`: memory takes in the experiment for good, the way a cell took in
its mitochondria. That is the bet behind this folder: experiments that last become memory, and none are lost.

Where it comes from: Max, 2026-10-13 ("skills and plans can have sex and reproduce") and 2026-10-14 ("mutation, egg
laying, cloning, copying, viral propagation"), found by prompt-genealogy; and the brain charter (2026-10-27).

Not yet: nothing does this automatically. A session does it when the pulse shows RIPE seeds. Whether that becomes
routine is Max's call (CONTEXT.md).

Offspring: `../hybrids/2026-11-05_uptake.md` (2026-11-05) proposes a fifth way, uptake: a seed takes in material from
outside the brain, at a repair moment, and keeps it only if it is expressed. The four ways above stay as they are.
