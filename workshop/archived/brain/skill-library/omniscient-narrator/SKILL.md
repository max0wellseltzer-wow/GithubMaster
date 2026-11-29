---
name: omniscient-narrator
description: Tabulate which actor knows which artifact after each step of a plan and flag steps that use knowledge the actor never received. Use this whenever Max hands a plan with several people, jobs or sessions in it and wants the information gaps. Pairs with peer-handoff, handoff-pack and adversary-eye.
---

# omniscient-narrator

A **plural** lens: it reads the plan as a narrator who can see inside every head at once. After each step it records who knows which artifact. Artifacts are the content words a step makes or touches. Hand-offs are steps like "tell / send / post / share ... to X". It flags a GAP when an actor uses an artifact another actor made and nobody handed over. At the END it lists who never sees what.

## The tool (ships with this skill)

```
python omniscient_narrator.py <plan file|steps> [--json]
python omniscient_narrator.py --selftest
```

```python
from omniscient_narrator import apply
v = apply(["Claude: build the risk report", "Max: approve the risk report"])
```

Example finding: `step 2 GAP: Max uses 'report' made by Claude and never handed over`

## Uses and limits

- Actors come from a `Name: step` prefix or a leading known role (Max, Claude, cron, cloud, CI ...). Any other step belongs to "doer".
- "The result / the change / it" is read as the previous step's artifact. This is a heuristic, and pronoun chains can mislead it.
- It sees only what the plan text says. Knowledge passed through channels the plan does not mention (a shared file, a mailbox) reads as a gap.
