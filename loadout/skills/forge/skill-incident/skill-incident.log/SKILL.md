---
name: skill-incident-log
description: Records a skill misfire as one line for later replay. Use when the user says a skill 'did not work', 'should have kicked in' or 'was wrong', or you notice one misfire.
---

# Skill incident (log)

Real mistakes are the best tests: they happened once, so they can happen again. GithubMaster keeps every
real mistake as one line (`workshop/bench/incidents.txt`) and replays them until a fix holds. This does the
same for skills.

## Steps

1. Ask, or read from the conversation, these five things. Quote what was typed exactly, never reworded.
   - **skill**: which skill (or which skill should have run)
   - **want**: one of `trigger` (it should have started), `quiet` (it should not have started),
     `output` (it started but the result was wrong)
   - **typed**: the user's message, word for word
   - **happened**: what happened instead, in one line
   - **right**: what the right result would have been, in one line
2. Append one line to `incidents.txt` in the skill's own folder (where its SKILL.md is; in GithubMaster,
   the catalogue folder `loadout/skills/<theme>/<idea>/<idea>.<variant>/`, so it is not lost on reinstall):
   ```
   <YYYY-MM-DD> | <skill> | <want> | <typed> | <happened> | <right> | OPEN
   ```
   Use ` | ` between fields. Replace any `|` inside a field with `/`. Ask before creating the file.
3. Tell the user: "Logged as OPEN. It becomes a test: skill-incident-replay."

## Rules

- One line per incident. Never merge two.
- Never edit an old line except its last field (OPEN -> HELD, set only by the replay).
- The typed message is copied exactly, even with typos: a typo may be why the skill did not trigger.
- Private data in the typed text (names, keys, emails): replace with `<name>`, `<key>` and say you did.

## When

Record a skill misfire as one line the moment it happens - the skill did not trigger when it should have, triggered when it should not, or gave the wrong output - with what was typed, what was wanted and what happened. Use when the user says a skill "did not work", "should have kicked in", "was wrong", or when you notice a skill misfire yourself. Each line later becomes a replay test (skill-incident-replay).
