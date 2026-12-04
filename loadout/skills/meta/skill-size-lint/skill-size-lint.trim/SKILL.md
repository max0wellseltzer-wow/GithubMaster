---
name: skill-size-lint-trim
description: Bring an over-cap SKILL.md under 8,192 bytes by moving its longest reference section into a references file and leaving a one-line pointer, after the user approves the move. Use when skill-size-lint-check reports a body over the cap, or when a skill is too long to read whole. Asks before every file change.
---

# Skill size lint (trim)

A long skill body costs its whole size every time it is used. Reference material (tables, long examples, background) can
sit in a references file, read only when needed. This moves the longest such section out, and keeps the steps in the body.

## Steps

1. Measure the skill: `python3 -B {{GHM}}/loadout/kits/limit/skills/skills.cap/skill_cap.py <SKILL.md> --cap 8192`.
   Note the bytes over the cap.
2. Find the longest section that is reference material, not steps: a background list, a long table, an example. Use
   `grep -n "^## " <SKILL.md>` to see the sections, and their sizes by line.
3. Plan the move: the section goes to `references/<section-name>.md` beside the SKILL.md, and the body keeps one line:
   `The full list is in references/<section-name>.md; read it when you need it.`
4. Show the user the section to move, the new file's path, and the new body size. Ask: "Move this section to references/?"
   Wait for a yes.
5. After a yes, make the move. Measure again. If the body is still over the cap, repeat from step 2 with the next section.
6. Report the before and after sizes.

## Rules

- Never move a step. Steps stay in the body, in order.
- Never delete text. Moving keeps every word.
- Ask before each move, one section at a time.
- The references folder is read by name from the body. Check that the pointer's path exists after the move.
