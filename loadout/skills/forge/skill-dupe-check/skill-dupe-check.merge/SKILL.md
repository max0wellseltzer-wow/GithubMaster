---
name: skill-dupe-check-merge
description: Find skills from different ideas doing nearly the same job (description overlap) and plan merging each pair into one skill with variants. Use in upkeep or for "merge duplicate skills".
---

# skill dupe check (merge)

```bash
python -B {{GHM}}/loadout/skills/forge/skill-dupe-check/skill_pairs.py [DIR ...] [--min 0.30] [--top 20]
```

Variants of one idea are skipped on purpose. For each printed pair read BOTH SKILL.md bodies, then decide:
- SAME JOB: plan one skill folder `<idea>/<idea>.<variant>` per old skill, one shared script; old names listed.
- NEAR, different input or output: keep both, sharpen each description so they stop competing for the same prompt.
- FALSE HIT (shared words only): keep both.
Write the plan as `pair | overlap | verdict | moves`. Move or delete skill folders only after the owner's yes, then
`python {{GHM}}/loadout/skillsGHM.py check` must say ok.
