---
name: librarian
description: Finds one of Max's thousands of stored skills with find.py, then reads and follows it. Use when Max names a skill or asks for one, such as "decision-menu", "land-a-change" or "finish-everything".
---

# Librarian

The custom skills live in brain's `skill-library/<name>/SKILL.md` (cloud: start the session with the brain repo too). Claude Code doesn't load them, so
they cost no tokens until one is read.

1. `python .claude/skills/librarian/find.py <task words>` prints the best matches as
   `score  name  path  - description`. Use `-n 20` for more, and `--name <name>` for an exact name.
2. Read the top match's SKILL.md and follow it. Its scripts sit next to it, so run them from
   `skill-library/<name>/`, not from `.claude/skills/<name>/`.
3. When Max types `/<name>` for a custom skill, use `--name <name>` and follow it the same way.

A hit marked `[ghm]` is in GithubMaster's own catalogue: `--name <name>` prints the command that installs it.

Nothing is found? Try other words (a synonym, or the thing being changed). Never read `skill-library/` whole,
and never read its INDEX.md whole either (it is 121 KB).
