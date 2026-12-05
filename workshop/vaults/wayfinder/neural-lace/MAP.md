# Map: neural-lace

Made 2026-12-04 by workshop/build/makeGHM.py. How a map works: workshop/vaults/wayfinder/VAULT.md.

## Destination

preset lace-one: a neural lace for Claude Code sessions, measured against bare with every run RIGHT

True when done: a session with preset `lace-one` (1) has prompts that code can answer answered with no model request
(`route.reflex`), (2) is told at prompt time where past sessions like it went, and stays silent when it does not know
(`route.focus` on the table `index.synapse` learns from transcripts), and (3) costs less per RIGHT answer than its
base on the bench. Checks: each piece's `--selftest`; `synapse.py replay` (0 tokens); one live `claude -p` run of a
reflex; bench rows for ticket 04. The maker is the saved workflow `lace-loom` (`.claude/workflows/lace-loom.js`): each
run takes this map's frontier, builds, proves and knits. Grounding: `workshop/vaults/sources/research/2026-12-04_neural-lace/`.

## Layers (Max, 2026-12-04: "a layer that is run on hardware and one that runs on the cloud and layers that connect them")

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

## Notes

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

## Decisions so far

- [05-hidden-helpers](05-hidden-helpers.md): usageGHM.py now counts workflow helpers (agent-*.jsonl at any depth); benchGHM already did through budget.bill
- [01-synapse](01-synapse.md): Built: index.synapse names the files a prompt will touch (replay hit@3 0.867, de-biased 0.656, one machine); held two attack lenses in round 8.
- [02-reflex](02-reflex.md): Built: route.reflex answers an exact read-only phrase with a command's output and no model request; held two attack lenses in round 8.
- [03-focus](03-focus.md): Built and holds, but no saving shown: replayed cards were right 9 of 18 times and came with 0 searches saved; the paid bench arm waits.
- [07-nerve](07-nerve.md): Built as route.nerve: never differs from the Python hook on 960 events, about 1.7 ms against 77 ms; it saves milliseconds, not tokens; held two attack rounds with nothing blocking
