# Handoff 2026-12-18: the 17 stitchings

For a more advanced model that builds 17 "stitchings" (cross-domain joins between GHM pieces) in waves.

## Read first (rules)
- `CLAUDE.md`, `workshop/maps/DEEPER.md`, `CONSTITUTION.md`.
- Sessions cannot edit the main folder: `git worktree add .claude/worktrees/<name> -b <name>`, edit and commit there, merge into your session branch, push.
- Done = `python -B workshop/bench/verifyGHM.py` prints `VERIFY OK` (about 3 minutes; run in background).
- Extend existing tools, never build a second one (graphify or fractal find first).
- Do not edit `config/checks.txt` or `config/twins-allowed.txt` (Max's lists).
- Never open `workshop/archived/`.
- Every claim is unproven until a bench row proves it. Nothing was prototyped except stitching 1.

## What was built
- Stitching 1 hint: `loadout/doctorGHM.py` gained `wired_by(source)`; each "not run" line now ends with `(wire it: python loadout/kits/.../install.py <repo>)`. Selftest has two new cases (58 total).
- Not done: running a bench proof at install time, because few bench files name the unwired hooks.
- Needs Max's go-ahead before wiring: the 11 unwired hooks cache_keep, compact_indra, compact_keep, guide_brace, loom_deck, memory_cloud, plan_guard, read_ledger, save_ladder, shutdown_stub, trim_pointer, and "RTK is off".

## The stitchings
1. bench-doctor: bench proofs set the doctor's "not run" list; doctor prints the failing proof.
2. guard autopsy: every guard block writes a memory failure; starts/ preloads the top few.
3. graph compaction: compact_keep ranks what survives by graphify centrality (god_nodes, affected).
4. card ledger: read_ledger logs card vs file reads; thin cards go to a build/ queue.
5. preset tuner: same ticket under each preset in bench/tournaments; winner per task shape in maps/; starts/ picks.
6. burst handoffs: Max's burst control (order, rhythm, depth) as a handoff format, one proving command per burst.
7. vault to skill: vaults/ notes cited 3+ times by memory searches proposed as skills/ via proposals/; unused skills pruned.
8. stack/cloud diff: cloud-environment/ vs recorded stacks/; flags drift (like "RTK is off").
9. twin detector: fractal find + twins-allowed.txt check inside the build/ scaffold.
10. watch to limit: watch stream drives limit tightening in steps.
11. mirror replay: mirror replays recorded tool calls against a changed guard/check; reports newly blocked/allowed.
12. surface from maps: plugins and clients generate command lists from maps/PIECES.md.
13. PR memory: review "don't do X" becomes a path-scoped decisions memory.
14. graph-split loom: loom splits helpers on graphify communities so none share one.
15. constitution checks: each CONSTITUTION rule tagged with its enforcing check; verifyGHM fails on an untagged rule.
16. research to bench: a research/ claim must carry a bench recipe; lab/ runs it; status proven/refuted.
17. self-staging start: starts/ writes a one-screen briefing from doctor, memory, last handoff, PR state, with the next proving command.

## The 88 chains (numbers are stitchings)
**Pairs (30):** 1→17, 2→13, 3→14, 4→9, 5→17, 6→3, 7→12, 8→1, 10→3, 11→2, 15→11, 16→5, 13→15, 9→16, 14→6, 12→4, 17→10, 7→2, 8→15, 1→5, 4→3, 10→16, 11→1, 6→13, 9→7, 15→17, 3→16, 14→11, 12→8, 2→5.

**Triples (30):** 2→7→12, 1→8→15, 4→9→7, 3→14→6, 10→3→17, 16→5→17, 13→2→11, 11→1→15, 9→12→7, 6→17→10, 8→12→1, 5→10→3, 14→9→11, 7→16→1, 4→3→6, 13→7→15, 15→9→16, 2→10→5, 17→13→6, 12→16→8, 1→2→17, 3→11→14, 5→4→9, 8→10→16, 6→11→13, 15→2→1, 7→3→12, 9→8→15, 14→10→5, 16→13→17.

**Quads (18):** 2→13→7→15, 1→8→12→17, 4→3→14→6, 10→5→16→17, 9→4→7→12, 11→2→15→1, 6→14→11→13, 3→16→5→10, 8→15→9→1, 13→2→10→3, 12→7→16→4, 17→6→3→13, 5→9→14→11, 1→4→15→17, 7→9→16→8, 2→11→14→6, 10→17→12→1, 16→15→13→7.

**Loops (10):** 1→8→15→9→1, 2→13→7→12→4→2, 3→14→6→17→3, 16→5→10→3→16, 11→1→15→2→11, 17→6→13→7→15→17, 4→9→7→12→8→4, 14→11→5→10→14, 12→16→1→17→12, and the full ring 1→2→…→17→1.

## Wave plan
- Wave 0 (done): stitching 1 hint.
- Wave 1, no new data: 15, 8 (extends doctor.cloud), 9, 11.
- Wave 2: 2+13 (one failure ledger), 17, 3+4, 12.
- Wave 3, needs measurement and Max's rulings (paid bench runs, burst control, defaults audit, RTK): 5, 10, 16, 6, 14, 7. Do not buy runs without Max.
- Last: the ring.

## Open items
- Max's go-ahead to wire the 11 hooks and RTK.
- Max's rulings and budget for paid bench runs and burst control.
- Install-time bench proof (stitching 1 remainder).

## State
`verifyGHM` printed `VERIFY OK (5 proofs)` on the original worktree.
