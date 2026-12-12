---
name: maestro-10-no-novelty
description: SKILL Maestro 10 of 13 (v8g, "no novelty") - the historical Maestro build whose distinct idea is novelty leaves the ranking. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 10, maestro v8g, "no novelty", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 10: no novelty (v8g)

The Maestro build v8g, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v8g.py).
Distinct idea, on top of maestro 9 (v8f): novelty leaves the ranking (E31: first-pick drift came from the global 'times chosen' term); exploration lives only in the curiosity slot and menu B.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-10-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-10-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
