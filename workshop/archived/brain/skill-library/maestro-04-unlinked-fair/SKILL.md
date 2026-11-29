---
name: maestro-04-unlinked-fair
description: SKILL Maestro 4 of 13 (v6b, "unlinked fair") - the historical Maestro build whose distinct idea is the network reading no longer penalises skills with no 'Pairs with' links. Picks skills for a task from the whole skill library this folder sits in. Use only when the user asks for maestro 4, maestro v6b, "unlinked fair", or wants to run or compare the Maestro versions side by side; for everyday skill picking use skill-maestro.
---

# Maestro 4: unlinked fair (v6b)

The Maestro build v6b, installed as-is (maestro.py is a byte copy of skill-maestro-workspace/maestro.v6b.py).
Distinct idea, on top of maestro 3 (v6a): the network reading no longer penalises skills with no 'Pairs with' links (bench E07: a planted new skill fused 8th), and Max's topic metrics count in each skill's record.

It reads the skill library it is installed in (the parent folder: skill-library, 2539 skills on 2026-11-24) through
skill-finder, skills-index, skill-graph, max-lexicon and skill-compose. Its 18-dial panel is maestro_dials.md (every
value is the code's default). Keep its state apart from skill-maestro's and the other versions' by always passing
`--state ~/.claude/maestro-04-state` (without it the state is the shared ~/.claude/skill-maestro-state).

    python maestro.py --selftest
    python maestro.py score "the task in plain words" --state ~/.claude/maestro-04-state [--top 6] [--json]
    python maestro.py --help      # every command of this version

Not installed: the `selfcheck` pipeline (selfcheck/ belongs to skill-maestro and tours its newer commands).
