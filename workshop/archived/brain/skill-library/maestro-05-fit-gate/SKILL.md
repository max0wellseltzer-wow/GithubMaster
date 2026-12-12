---
name: maestro-05-fit-gate
description: SKILL Maestro 5 of 13 (v7c, "fit gate") - the historical Maestro build whose distinct idea is the FIT gate. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 5, maestro v7c, "fit gate", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 5: fit gate (v7c)

The Maestro build v7c, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v7c.py).
Distinct idea, on top of maestro 4 (v6b): the FIT gate (does the chosen skill actually work on the task's subject: FIT CHECK) and input kinds (KIND_MISMATCH flag).

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-05-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-05-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
