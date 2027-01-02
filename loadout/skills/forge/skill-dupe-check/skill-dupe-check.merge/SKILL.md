---
name: skill-dupe-check-merge
description: Find skills from different ideas doing nearly the same job (description overlap) and plan merging each pair into one skill with variants. Use in upkeep or for "merge duplicate skills".
---

# skill dupe check (merge)

```bash
python -B {{GHM}}/loadout/skills/forge/skill-dupe-check/skill_pairs.py [DIR ...] [--min 0.30] [--top 20]
```

Then run the body check, which finds a copy that was given a new name and description (it compares 8-word runs of
the two bodies; 0.40 or more of the shorter one is a twin; it compares every pair, so keep to a few hundred skills):

```bash
python -B {{GHM}}/loadout/guards/skill/skill.twin/skill_twin.py --all [DIR ...]
```

Variants of one idea are skipped on purpose. For each printed pair read BOTH SKILL.md bodies, then decide:
- SAME JOB: plan one skill folder `<idea>/<idea>.<variant>` per old skill, one shared script; old names listed.
- NEAR, different input or output: keep both, sharpen each description so they stop competing for the same prompt.
- FALSE HIT (shared words only): keep both.
Write the plan as `pair | overlap | verdict | moves`. Move or delete skill folders only after the owner's yes, then
`python {{GHM}}/loadout/skillsGHM.py check` must say ok.

After a merge or a description edit, check that what people type still reaches the skill:
`python -B {{GHM}}/loadout/skills/forge/skill-dupe-check/skill_pairs.py [DIR ...] --route` asks each skill's
`evals/*/prompt.md` (or `--cases FILE-or-DIR`, JSON with should and should-not prompts). It matches words, not meaning.
