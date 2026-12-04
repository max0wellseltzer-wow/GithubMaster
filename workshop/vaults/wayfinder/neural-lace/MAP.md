# Map: neural-lace

Made 2026-12-04 by workshop/build/makeGHM.py. How a map works: workshop/vaults/wayfinder/VAULT.md.

## Destination

a lace of proven strands that take recurring model work out of Claude sessions, each merged on measured savings net of its rent

Done when every strand in the lace has a bench row showing its saving above its rent, the ones that lose are
cut, and `.claude/workflows/neural-lace.js` can run a round that finds nothing new to build. Check:
`python -B workshop/bench/armsGHM.py` for the rows, `python -B workshop/build/makeGHM.py frontier neural-lace`
empty.

## Notes

- Tickets: `NN-<slug>.md` beside this file, made with `python -B workshop/build/makeGHM.py ticket neural-lace <slug> "<question>" --type <type>`.
- What can be worked now: `python -B workshop/build/makeGHM.py frontier neural-lace`.
- Settled with Max while charting: (his words, quoted, with the date)
  - 2026-12-04: "craft the workflow" (the neural-lace workflow, `.claude/workflows/neural-lace.js`); "finish
    literally everything"; "good let them design something else" (round 2 on the sites round 1 left).
- How a round runs: `Workflow({scriptPath: ".claude/workflows/neural-lace.js", args: {strands, go, sites?}})`.
  The saved-name form can run a copy cached at session start: after editing the script, pass scriptPath.
- Rounds so far: round 1 (7 agents, 0.78M tokens) built nothing: designers wrote cautions into `blocked` and any
  text there killed the design (fixed: status + caveats). Round 2 (24 agents, 2.83M tokens) built 3 strands
  into PR #186 and 1 into the brain repo (brain PR #21).

## Decisions so far
- Strands kept (built, UNMEASURED): defs-where (index.defs `--where` + prompt hook), usage-digest
  (`armsGHM.py --digest`), watch-ci-reason-at-start (reason keyed on the commit; a cancelled run is not a
  failure), brace-name-match (brain: a prompt of 4 words or fewer that names a brace gets it).
- Killed, do not rebuild without the evidence named: wait-loop-gate (the transcript's waits were single polls, so
  a refusal only adds a turn; needs repeated sleep-polls of one job); findroot-refuse (a root find cost ~0.5 s and
  at most 5 lines, against 38-54 ms rent on every Bash call); error-atlas-failure-wire (no entry is shown to
  recur, and a stored fix can be a destructive command; needs a measured recurrence count); denials gate
  (NO_STRAND: rows hold counts, not causes; ticket 05); compaction defaults and reads.once in lean-long (both
  Max's config calls; reads.once was cut on his word 2026-11-23); recall.focus per question (the piece exists;
  quality floor 28/36 vs 31/36 on his handoffs).
- [04-digest-in-survey](04-digest-in-survey.md): the Survey runs armsGHM --digest and reads this map's kept and killed strands

