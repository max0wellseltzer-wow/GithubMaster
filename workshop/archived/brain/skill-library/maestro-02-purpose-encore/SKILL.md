---
name: maestro-02-purpose-encore
description: SKILL Maestro 2 of 13 (v5, "purpose encore") - the historical Maestro build whose distinct idea is PURPOSE plus encore (the sheet ties the task to the open project phase; encore conducts a session). Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 2, maestro v5, "purpose encore", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 2: purpose encore (v5)

The Maestro build v5, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v5.py).
Distinct idea, on top of maestro 1 (v4): PURPOSE (the sheet says how the task serves the project's first open phase), reflect (keyword traps, wallflowers, duets), learned duets as network edges, and `encore`, the conductor across a session that names the next phase.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-02-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-02-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
