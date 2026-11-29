---
name: structures-regenerate
description: Regenerates every page in brain/structures (organs, species, families, errata, cards, runs, findings, per-project) and reads the one STRUCTURES line it prints. Use this whenever the library, the plan, DECISIONS.md or the handoffs changed and a session wants the brain's structures current before reading them.
---

# structures-regenerate

1. Run `python -I brain/structures/make_all.py --quick` (a minute) or without `--quick` to also re-run every skill's read-only commands (about ten minutes).
2. Read the last line: `STRUCTURES <n> skills fired, <m> with broken commands, <k> duplicate families, regenerated in <s> s`.
3. Compare it with the previous STRUCTURES line in the last commit of `brain/structures/RUNS.md` (`git log -1 -p --format= -- brain/structures/RUNS.md | grep '^[-+]' | head`). Report the three numbers that moved.
4. Commit `brain/structures/` by name. Edit no page by hand; every page says "do not edit".

Born from: structures. Parents: make_all.py, pulse.ps1 (the idea of one vital-signs line).

Status: runs another structure (the first skill of the run-other form over brain/structures). Not yet judged.
