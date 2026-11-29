---
name: maestro-01-dial-panel
description: SKILL Maestro 1 of 13 (v4, "dial panel") - the historical Maestro build whose distinct idea is the dial panel. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 1, maestro v4, "dial panel", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 1: dial panel (v4)

The Maestro build v4, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro_v4.py).
Distinct idea: the dial panel (maestro_dials.md, EXPECTED_DIALS count and a LOCKED spine checked at load, its sha in every run row), the excitement tax (fascination never counts as evidence), the intents reading and one example query per skill in the pool.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-01-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-01-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
