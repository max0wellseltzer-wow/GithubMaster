---
name: maestro-09-question-record
description: SKILL Maestro 9 of 13 (v8f, "question record") - the historical Maestro build whose distinct idea is the record per (skill, question) with a Thompson curiosity pick. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 9, maestro v8f, "question record", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 9: question record (v8f)

The Maestro build v8f, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v8f.py).
Distinct idea, on top of maestro 8 (v8e): the record per (skill, question): `score --questions Q1,Q2`, stats counted only from runs that share a question, and a Thompson-draw curiosity pick.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-09-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-09-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
