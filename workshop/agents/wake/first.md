Make more of GHM actually work. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

What I already found, so you do not re-read it:
- The run of 2026-12-31 ran 134 pieces in real sessions with `liveGHM.py all` and the `wake-task` sheets, for $3.22. Its rows were
  lost, so the ladder still counts those pieces as unproven: `workshop/bench/LIVE.md` and workshop/agents/reports/wake.md say which
  work. The owner asked for this second run on 2026-12-31 ("Both").
- What helps most, in this order. (1) The 109 pieces in a stack that no live case makes act: write their cases in
  `workshop/bench/livecases/`, run them, mend what stays silent. (2) Then `liveGHM.py all` once, about $3, so that every proven
  piece has its row again. Look that the rows are in `workshop/bench/usage.d` before you go on: they are what was lost.
- The 5 pieces `lookGHM.py unused` names stay out for a written reason, or wait for the owner's word to retire them. Leave them; that
  target may stay unmet. The locked core (`loadout/core.jsonl`) is the owner's: put a change to one of its pieces in the report.
- Everything below is from before that run.
- Ladder at 7ee64536: P-1 6, P0 91, P1 18, P2 217, P3 13, P5 2, of 347. Only 15 pieces (4%) ever ran in a paid session.
- 91 pieces sit at P0 only because their selftest has no speed budget (verify printed "85 with no budget yet").
- The ladder's advice for P3 was "an arm x+<piece> on a sheet", but benchGHM could not run a + arm (only `p~piece` and
  `p@KEY=v`; the + arms in usage.d are old hand-built ones). This branch adds `<preset>+<piece>` arms to benchGHM:
  split_plus, install_piece (needs first, as applyGHM.needed reads them), arm_sha for the rows' pieces_sha, and
  arm_selftest cases. `x+<piece>` is the piece alone: the arm atlasGHM compares with bare for a receipt. A piece with a
  + in its name (unsaved.push+ask) is kept whole, and ladderGHM's rowed check now finds it.
  So: `benchGHM.py --exam <repo> --questions <sheet> --arm bare --arm x+<piece>` puts a piece on P3.
- A haiku exam run costs about $0.03 to $0.15 (usage.d rows carry cost_list_usd). The launcher refuses bench
  commands once USD {{BENCH}} of rows since launch exist.
- P-1 pieces include kits/remember/unsaved/unsaved.push+ask (`ladderGHM.py --piece <name>` shows each piece's rungs).
- Unreachable (16): claims.laws, guard.seal, law.edge, nap.stale, flow.guards, cache.startpack, switchboard.base,
  switchboard.trial, route.reflex, unsaved.push+ask, briefs.style, lift.antigram, lift.delta, lift.numbers,
  lift.second, lift.spark. workshop/research/2026-12-24_built-not-used/README.md ("Left out, and why") gives reasons
  for several. Respect them: a reasoned "stays out" goes in the report as a retire proposal.
- Exams: --questions takes a sheet such as workshop/vaults/wayfinder/first-whole-preset/recall-exam-hard.toml.
  `python -B workshop/bench/nextGHM.py` lists the sheets with a price per run.
- Owed promises (vows.py) belong to bench-buyer, not to you.
