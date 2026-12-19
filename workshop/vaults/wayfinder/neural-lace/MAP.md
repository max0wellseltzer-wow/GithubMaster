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
- [05-denial-causes](05-denial-causes.md): reopened 2026-12-19 as a count only (dropped with 03 on 2026-12-05; 03 itself was then measured): bench rows fill `denied_again`, no new runs


## Lace-one series (from the jolly-gates branch, PR 188)

A second run of tickets in this folder (01-synapse to 13-session-growth), charted the same day toward the preset `lace-one`. Its own map follows; its numbers do not collide with the tickets above by name.

### Destination

preset lace-one: a neural lace for Claude Code sessions, measured against bare with every run RIGHT

True when done: a session with preset `lace-one` (1) has prompts that code can answer answered with no model request
(`route.reflex`), (2) is told at prompt time where past sessions like it went, and stays silent when it does not know
(`route.focus` on the table `index.synapse` learns from transcripts), and (3) costs less per RIGHT answer than its
base on the bench. Checks: each piece's `--selftest`; `synapse.py replay` (0 tokens); one live `claude -p` run of a
reflex; bench rows for ticket 04. The maker is the saved workflow `lace-loom` (`.claude/workflows/lace-loom.js`): each
run takes this map's frontier, builds, proves and knits. Grounding: `workshop/vaults/sources/research/2026-12-04_neural-lace/`.

### Layers (Max, 2026-12-04: "a layer that is run on hardware and one that runs on the cloud and layers that connect them")

| layer | where it runs | what it is | tickets |
|---|---|---|---|
| nerve | on the machine, native code, about a millisecond | decides whether an event needs anything before an interpreter starts | 07 |
| table | on the machine, Python | what was learned and the rules: `index.synapse`, `route.reflex`, `route.focus` | 01 02 03 |
| cortex | on the machine, native code | a trained scorer, only if it beats the table on replay | 08 |
| session | Claude Code's hook events | where the layers above touch a session; the preset `lace-one` | 04 |
| carry | the repo, between PC and cloud | what one machine learned, moved to the other without prompt text | 09 |
| sleep | the cloud, while no session is open | re-learn, replay, prune, report drift; the workflow `lace-loom` builds and proves | 10 |
| model | Anthropic's machines | the only layer nothing here can reach: the lace decides which bytes are sent to it and when | - |

Each layer may only hand work down when it has shown the layer below would do nothing, or pass it up unchanged.
A lower layer never answers in place of a higher one (ticket 07's one rule).

### Notes

- Tickets: `NN-<slug>.md` beside this file, made with `python -B workshop/build/makeGHM.py ticket neural-lace <slug> "<question>" --type <type>`.
- What can be worked now: `python -B workshop/build/makeGHM.py frontier neural-lace`.
- Settled with Max while charting: "This neural lace will also be a brace that Claude sessions can rest on and almost run
  zombie-like, except for the very most essential bits that actually require Claude's processing" (2026-12-04);
  "go with your own taste-judgment" (2026-12-04); "map everything so we have the context actually needed" (2026-12-04).
- Native code is in scope by Max's word: "the neural lace is made at least partially out of lower level code languages if
  not system languages because we need close access (we need to hand shake the hardware to actually come anywhere close
  to our goals for the neural lace" (2026-12-04). A hook stays standard-library Python wherever no native program is built.
- No new kit family: the strands sit in families Max agreed in first-whole-preset ticket 19 (`index`, `route`).
- Not rebuilt, on the evidence in first-whole-preset: rule cards told to every session, a graph map at start, the
  smallest possible start, caveman replies. The lace adds text only where the table has learned a habit.

### Decisions so far

- [05-hidden-helpers](05-hidden-helpers.md): usageGHM.py now counts workflow helpers (agent-*.jsonl at any depth); benchGHM already did through budget.bill
- [01-synapse](01-synapse.md): Built: index.synapse names the files a prompt will touch (replay hit@3 0.867, de-biased 0.656, one machine); held two attack lenses in round 8.
- [02-reflex](02-reflex.md): Built: route.reflex answers an exact read-only phrase with a command's output and no model request; held two attack lenses in round 8.
- [03-focus](03-focus.md): Built and holds, but no saving shown: replayed cards were right 9 of 18 times and came with 0 searches saved; the paid bench arm waits.
- [07-nerve](07-nerve.md): Built as route.nerve: never differs from the Python hook on 960 events, about 1.7 ms against 77 ms; it saves milliseconds, not tokens; held two attack rounds with nothing blocking
