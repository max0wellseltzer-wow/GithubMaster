---
name: maestro-12-stable-picks
description: SKILL Maestro 12 of 13 (v8i, "stable picks") - the historical Maestro build whose distinct idea is the stability ensemble. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 12, maestro v8i, "stable picks", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 12: stable picks (v8i)

The Maestro build v8i, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v8i.py).
Distinct idea, on top of maestro 11 (v8h): the stability ensemble (E34): each pick is re-scored with one sentence left out; a pick in >= 75% of the variants' top 6 is labelled STABLE.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-12-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-12-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
