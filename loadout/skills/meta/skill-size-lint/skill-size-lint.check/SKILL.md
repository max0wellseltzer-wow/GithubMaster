---
name: skill-size-lint-check
description: Lists SKILL.md files over 8,192 bytes or naming one program's tool. Use before installing skills, after editing a SKILL.md, or asked 'is this skill small enough'. Reads only.
---

# Skill size lint (check)

A skill's body is read whole when it is used, and a body over the cap gets cut by some programs. Tool names tied to one
program also make a skill fail on other programs. This checks both, and names each fault.

## Steps

1. Choose the skills: a folder of skills, or one SKILL.md. For a repo's own skills use `.claude/skills`.
2. Run the check with the cap:
   `python3 -B {{GHM}}/loadout/kits/limit/skills/skills.cap/skill_cap.py <folder or SKILL.md> --cap 8192`
3. Read the output. The exit code is 1 when a body is over the cap. A body over the cap is a fault. A tool name in prose
   is a note, not a fault; it is listed for the author.
4. For each over-cap skill, report its size in bytes and how many bytes over it is.
5. Report in the shape below. Do not change any file here. For trimming, use skill-size-lint-trim.

## Shape

```
SKILLS: <n> read, <f> over the 8,192-byte cap
OVER:   <name> <bytes> B (<over> over)
NOTE:   <name>: names "<tool word>" in prose - reword as an action
RESULT: all within cap | <f> to trim
```

## Rules

- Read only. The size is in bytes, not words.
- A body under the cap can still be too big to read whole. Say so if a body is over 6 KB.

## When

Check that every SKILL.md body is under the size cap (8,192 bytes) and names no one program's tool, and list the skills that break either rule with their size. Use before installing skills, after editing a SKILL.md, or when someone asks "is this skill small enough". Reads only.
