---
name: maestro-11-baton
description: SKILL Maestro 11 of 13 (v8h, "baton") - the historical Maestro build whose distinct idea is the Conductor's Protocol as checkable state. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 11, maestro v8h, "baton", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 11: baton (v8h)

The Maestro build v8h, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v8h.py).
Distinct idea, on top of maestro 10 (v8g): the Conductor's Protocol as checkable state: `plan RUN SKILL --on SUBJECT "..."` and `baton RUN`, which prints the run's place (subject, questions, candidates, taste, commit, use, verdict, learn) and names the next move.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-11-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-11-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
