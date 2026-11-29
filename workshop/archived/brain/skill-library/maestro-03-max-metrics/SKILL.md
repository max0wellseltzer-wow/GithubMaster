---
name: maestro-03-max-metrics
description: SKILL Maestro 3 of 13 (v6a, "max metrics") - the historical Maestro build whose distinct idea is Max's own metrics and menus. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 3, maestro v6a, "max metrics", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 3: max metrics (v6a)

The Maestro build v6a, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v6a.py).
Distinct idea, on top of maestro 2 (v5): Max's own metrics and menus: rate picks on fascination, enjoyment, fun, curiosity, on-topic generation and research, relevant task doing (METRIC rows).

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-03-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-03-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
