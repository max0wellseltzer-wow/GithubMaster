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
  Round 3 (16 agents, 1.95M tokens) mined the 35 subagent transcripts of rounds 1-2: what parallel agents each
  re-did. 5 sites designed; 2 built into PR #186, 1 folded into the workflow, 2 killed. Sites left for round 4
  (over the cap): the main session's notification envelopes (63,500 chars in 9 reads), StructuredOutput rejected for
  missing keys (9 times in 7 agents), the same lookGHM query run by several agents. Not run as a round 4: the
  envelopes are the harness's (ReadNotifications), not this repo's; the missing keys got one line in RULES (give
  every required field in one call); the lookGHM repeats are a few small calls, under any strand's rent.

## Decisions so far
- Strands kept (built; measured 2026-12-05, decided 2026-12-06): defs-where (index.defs `--where` + prompt hook, SAVES 31%), usage-digest (CUT 2026-12-06: +59% tokens)
  (`armsGHM.py --digest`), watch-ci-reason-at-start (on trial) (reason keyed on the commit; a cancelled run is not a
  failure), brace-name-match (brain: a prompt of 4 words or fewer that names a brace gets it).
- Kept in round 3: watch.state (one line of a checkout's git state for an agent waiting on a background gate; one
  agent ran a 917-char git log + status bundle 55 times), trim.shell prefix (a long file's printed head is outlined
  too: 6,870 bytes to 3,957 in its selftest), and designers pointed at the makeGHM menu instead of the 7 KB build
  README (14 of 35 agents read it whole). All UNMEASURED in live sessions.
- Killed, do not rebuild without the evidence named: wait-loop-gate (the transcript's waits were single polls, so
  a refusal only adds a turn; needs repeated sleep-polls of one job); findroot-refuse (a root find cost ~0.5 s and
  at most 5 lines, against 38-54 ms rent on every Bash call); error-atlas-failure-wire (no entry is shown to
  recur, and a stored fix can be a destructive command; needs a measured recurrence count); denials gate
  (NO_STRAND: rows hold counts, not causes; ticket 05); compaction defaults and reads.once in lean-long (both
  Max's config calls; reads.once was cut on his word 2026-11-23); recall.focus per question (the piece exists;
  quality floor 28/36 vs 31/36 on his handoffs).
- [04-digest-in-survey](04-digest-in-survey.md): undone 2026-12-06 (Max): the Survey no longer runs armsGHM --digest and reads this map's kept and killed strands (undone 2026-12-06: digest cut, ticket 03)
- Killed in round 3: kit-card (its doneCheck could not fail; applyGHM has no --card); a second trim.shell cut for
  python cards (trim.pointer already cuts the same output to within 27 bytes); a reads-digest hook (its matcher
  missed every read but one, since agents read with pipes; the menu pointer above does the job).
- [01-defs-where-hook](01-defs-where-hook.md): Max 2026-12-06: keep the defs-where hook (-31% tokens, p 0.029).
- [02-stop-recommit-settle](02-stop-recommit-settle.md): Max 2026-12-06: patch merged into check_gate.py, live in the repo's Stop hook; the launcher's script is outside reach.
- [03-measure-strands](03-measure-strands.md): Max 2026-12-06: usage-digest cut, watch-ci on trial, defs-where kept.
- [05-denial-causes](05-denial-causes.md): dropped with 03 (Max, 2026-12-05)

