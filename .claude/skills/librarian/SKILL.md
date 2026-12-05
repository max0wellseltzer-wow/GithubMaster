---
name: librarian
description: Finds one of Max's ~2,500 custom skills (skill-library/, not installed) or ~8,400 found ones (skills-extras/found/). Run find.py with the task words, then Read the SKILL.md it names. Use when Max names or asks for a skill.
---

# Librarian

The custom skills live in brain's `skill-library/<name>/SKILL.md` (cloud: start the session with the brain repo too). Claude Code doesn't load them, so
they cost no tokens until one is read.

1. `python .claude/skills/librarian/find.py <task words>` prints the best matches as
   `score  name  path  - description`. Use `-n 20` for more, and `--name <name>` for an exact name.
2. Read the top match's SKILL.md and follow it. Its scripts sit next to it, so run them from
   `skill-library/<name>/`, not from `.claude/skills/<name>/`.
3. When Max types `/<name>` for a custom skill, use `--name <name>` and follow it the same way.

Nothing is found? Try other words (a synonym, or the thing being changed). Never read `skill-library/` whole,
and never read its INDEX.md whole either (it is 121 KB).
