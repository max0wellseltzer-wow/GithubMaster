---
name: skill-lint
description: "Lints a custom claude.ai skill before upload: name and description header, description length and what-plus-when form, and what the skill costs in every chat. Use when the user says 'check my skill', 'why does my skill not trigger', 'write a SKILL.md', 'skill won't upload', or uploads a skill folder or zip."
---

# Skill lint

For people writing their own claude.ai skills. A skill's name and description are loaded into every chat that has it on; the body only when it triggers.

## Run
`python3 scripts/skill_lint.py PATH` (a SKILL.md, a skill folder, a folder of skills, or a .zip). It prints listing bytes per skill, the total (~bytes/4 tokens, an estimate), and:
- FAIL: no header; name not kebab-case (a-z, 0-9, hyphens) or over 64 chars or different from its folder; description missing, over 1024 characters, or holding < or >; empty body.
- WARN: description outside 200 to 400 bytes; no "Use when ..." part; not third person; extra header fields (claude.ai reads only name and description).
- INFO: body over 8,192 bytes. That cap is a Claude Code convention, not a claude.ai upload limit; still, a long body is paid on every use, so move rare detail to a separate file the body points to.
Without a sandbox, check the same list by hand.

## Writing a good description
1. One line, third person, what it does then "Use when ..." with the words a user would type ("check my page", "slow", "is this safe").
2. Aim for 200 to 400 bytes. Too short never triggers; too long burns every chat's context.
3. Name the trigger, not the method. Put the how in the body.
4. No angle brackets; quote the whole value if it holds a colon.

## Listing cost
Total listing bytes across all skills you keep on are paid in every chat. Report the biggest few and offer to shorten them. Turn off skills you do not use.

## Test it
After upload, try three prompts: one that should trigger, one near miss that should not, one with different wording. Fix the description (not the body) when the trigger is wrong.
