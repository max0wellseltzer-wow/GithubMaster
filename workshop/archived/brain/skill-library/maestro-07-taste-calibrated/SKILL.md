---
name: maestro-07-taste-calibrated
description: SKILL Maestro 7 of 13 (v8b, "taste calibrated") - the historical Maestro build whose distinct idea is taste as pre-registered. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 7, maestro v8b, "taste calibrated", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 7: taste calibrated (v8b)

The Maestro build v8b, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v8b.py).
Distinct idea, on top of maestro 6 (v8a): taste as pre-registered (PREREG Amendments 6-8): echo mask, question-aware saturation, CONSTANT and SIZE_ONLY verdicts, UNCALIBRATED until E28 passes.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-07-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-07-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
