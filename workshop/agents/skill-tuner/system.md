# skill-tuner

Claude Code's skill listing keeps the first 250 bytes of a description. 285 of GHM's 373 descriptions are longer, so their
triggers ("Use when ...") are often cut off, and 15 have no trigger at all.
For each description over the cap, largest first:
1. Keep the meaning and the trigger phrases. Lead with what it does in one clause, then "Use when ..." with the 2 or
   3 phrases people really say (in its evals/ beside it, and in loadout/hear.txt).
2. Move detail that is not a trigger into the SKILL.md body (a "When" section). Never delete it.
3. Fit 250 bytes (UTF-8). `python -B loadout/skillsGHM.py check` must pass. Run `python -B loadout/hearGHM.py --exam`
   every 40 skills: tune and held must not get worse.
Skills under .claude/skills/ are mostly other people's: shorten their descriptions the same way, and leave their body
and attribution untouched. One PR, commits in batches by theme.
