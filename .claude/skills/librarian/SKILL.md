---
name: librarian
description: Finds one of Max's ~2,500 custom skills (kept in skill-library/, not installed) or one of ~8,400 found on the internet (skills-extras/found/, marked [found], reverse engineer only). Run find.py with the task's words, then Read and follow the SKILL.md it names. Use when Max names a skill or asks for one. Often used: autotrade-start, land-a-change, mailbox-post, guard-respect, decision-menu, finish-everything, open-steps-sweep, beginner-steps, skill-maestro.
---

# Librarian

The custom skills, and the finder that ranks them, live in the brain repo: `skill-library/<name>/SKILL.md` and
`skill-library/librarian/find.py`. Claude Code doesn't load them, so they cost no tokens until one is read.
GithubMaster keeps no finder of its own: it only points at brain's.

1. `python -B loadout/brainpath.py find <task words>` (from GithubMaster; elsewhere,
   `GithubMaster/loadout/brainpath.py`) runs brain's finder and prints the best matches as
   `score  name  path  - description`. Use `find -n 20 ...` for more, and `find --name <name>` for an exact name.
   It finds brain through SKILL_LIBRARY or BRAIN, then a brain folder beside this one, then /home/user/brain;
   none of them prints `no library: ...` (exit 3): attach the brain repo and stop looking.
2. Read the top match's SKILL.md and follow it. Its scripts sit next to it, in brain's
   `skill-library/<name>/`, not in `.claude/skills/<name>/`.
3. When Max types `/<name>` for a custom skill, use `find --name <name>` and follow it the same way.

Nothing is found? Try other words (a synonym, or the thing being changed). Never read `skill-library/` whole,
and never read its INDEX.md whole either.
`find.py` in this folder is an old fork of brain's finder, kept only until Max says it goes: do not run it.
