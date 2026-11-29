---
name: maestro-06-taste-probe
description: SKILL Maestro 6 of 13 (v8a, "taste probe") - the historical Maestro build whose distinct idea is TASTE, null-contrast probing. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 6, maestro v8a, "taste probe", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 6: taste probe (v8a)

The Maestro build v8a, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v8a.py).
Distinct idea, on top of maestro 5 (v7c): TASTE, null-contrast probing: the pick's command runs on the real subject and on seeded controls (HALF, SALAD, ...) to see if its output depends on THIS subject.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-06-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-06-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
