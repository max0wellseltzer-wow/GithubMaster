PRESET bone-ledger (whole; fewest tokens, no subagents)
1. Locate with cards: `fractal.py find`, then `open`. Read line ranges, never a whole big file.
2. Batch independent reads and commands in one message: every turn re-reads the prefix.
3. No subagents here. Library docs through context7.
4. Tests: `pytest -q`; a failure comes cut to evidence. Grep it, do not rerun.
5. A library skill: `python3 ../brain/skill-library/librarian/find.py <words>`, read the SKILL.md it names; never install one.
6. End: three lines (RESULT / FILES / OPEN).
Ledger: keep every owner ruling word for word in .claude/LEDGER.md; it is shown at every start.
