---
name: skill-size-lint-trim
description: Moves a SKILL.md's longest reference section to references/ with a pointer. Use when a SKILL.md is over the 8,192-byte cap, or asked to trim it. Asks before every change unless already approved.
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

## When

Use when a SKILL.md is over the 8,192-byte cap and must be trimmed, or when asked to move a section of a skill into references/ - move its longest reference section into a references file, leave a one-line pointer, report sizes before and after. Asks before every file change unless that move was already approved.
