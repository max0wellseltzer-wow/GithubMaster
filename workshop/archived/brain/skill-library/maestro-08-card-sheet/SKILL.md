---
name: maestro-08-card-sheet
description: SKILL Maestro 8 of 13 (v8e, "card sheet") - the historical Maestro build whose distinct idea is skill cards on the sheet. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 8, maestro v8e, "card sheet", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 8: card sheet (v8e)

The Maestro build v8e, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v8e.py).
Distinct idea, on top of maestro 7 (v8b): skill cards on the sheet (questions, input kind, assumes, not_for), card probes in the FIT CHECK, and `close RUN "why"` for runs never used for work.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-08-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-08-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
