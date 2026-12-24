# Deck and dechch ideas, built into GithubMaster

2026-12-24. Every idea in Max's Deck (its braces, memory, runners and gauges) and dechch (its braces, loop and memory) was
read against what GithubMaster (GHM) already has. Most were here already, often as the original. This page is the ledger
and the measurements of the memory part; [edits.md](edits.md) and [trials.md](trials.md) hold the other two groups.
Nothing here ran a paid session. "Replayed" means real history and no model; "tested" means its selftest only.

## What was built

| idea | what it is for | what GHM had | now | evidence |
|---|---|---|---|---|
| proven memory, facts with a half-life (Deck), note ages (dechch) | a note says whether it still holds | dated notes, never re-checked | `memory.base`: a note's proof, "PR N merged", "x.py gone" said beside it; a note whose proof fails stays out of the start | replayed, below |
| memory that learns what helps (both) | the notes sessions act on come first | counts worked out only for a report | `memory.base` ranks by use and age; `learn` counts at session end | tested |
| Watch questions (Deck), open questions (dechch) | what a session left open is not lost after one showing | the newest stub, shown once | `shutdown.stub` keeps open items until `done ID`, 6 showings or 14 days | tested |
| intentions (Deck) | "when X comes up, remember Y", at that moment | `capsule.date` (a day), `memory.graph` (a file's notes) | `capsule.cue`, and `memory.py add --when`; six of GHM's own notes are said this way (`config/cues.txt`) | tested; 0 bytes at start, where the six would be about 900 |
| editfix, near miss (both) | an Edit that would fail gets the right text | nothing | `edit.near`, on in GHM's own switchboard and in `quality` | replayed: edits.md |
| callers (Deck) | a changed function's calls still fit | `coupling.git` guesses from history | `callers.sig`, at the stop, on in GHM's own switchboard and in `quality` | replayed, and an A/B that changed its design: edits.md |
| subproof (Deck) | a helper's "tests pass" is checked too | `claims.tests`, `claims.files` at Stop only | both at SubagentStop as well | tested |
| askcover (Deck) | a file on the person's list is not dropped in silence | nothing | in `claims.files` | tested |
| registered trials, the brace book (both) | what a piece is worth in ordinary work, honestly | `armsGHM.py ab`: whole stacks, by hand, no odds | `switchboard.trial` | simulated: trials.md |
| rival hooks (dechch) | which other system's hooks run beside GHM's | `ghm context show` listed its own slots only | a line for each hook with no switch | tested |

## How each reaches a session

| piece | in GithubMaster itself | in another workspace |
|---|---|---|
| memory's order, marks and proofs | by itself, at every start | `memory.base` (stacks `full`, `max`, `knowing`...) |
| open items kept until closed | by itself, at every fresh start; `shutdown_stub.py done ID` | `shutdown.stub` |
| `capsule.cue` | by itself when a cue comes up; a session adds one with `memory.py add ... --when CUE`, named in the start text | stack `keepers` |
| `edit.near` | by itself, before an Edit that would fail | stack `quality` |
| `callers.sig` | by itself, at a stop with a call left broken | stack `quality` |
| `claims.tests`, `claims.files` | by themselves, at a stop | stacks `safe` and `orbit`; there they judge helpers too |
| `switchboard.trial` | by command: `ghm context trial`, in `ghm help` | its installer, on `switchboard.base` |

Judging a helper's report in GithubMaster itself needs one SubagentStop entry in `.claude/settings.json`, which sessions may
not write: `switchboard.py adopt` does the rest once Max adds it.

## Memory, replayed

`memory_replay.py` checked out the 45 commits of master (Dec 4 to 23) that changed `memory/`, and printed the start text a
session would have got, by the old `memory.py` and the new one. Which PRs had merged by then came from GitHub, not from git.

| over 45 starts | old | new |
|---|---|---|
| starts with no decision, failure, procedure or fact at all | 25 | 0 |
| starts that hand on a note about a PR as if it were open, when it had merged | 24 | 0 (35 such notes shown, all 35 marked) |
| notes shown: working / decisions / failures / procedures / facts | 210 / 29 / 24 / 0 / 31 | 83 / 85 / 83 / 35 / 73 |
| bytes, mean and most (cap 1,250) | 1,097 / 1,235 | 1,071 / 1,232 |

Cause: every working note was shown, newest first, and seven of them filled the cap. On 2026-12-24 none of the other 74 notes
reached a session, Max's own preferences among them. Cost: a start takes 146 ms where it took 74 (one `git log`).
Tried and dropped: letting notes with a merged PR give way to older ones. It hid "what is left after PR 452", which was the
newest open work, and brought up older notes that were no truer.
Not measured: whether a session does better work for it.

## Already here

Nothing was built for these; the piece named does the job.

| Deck, dechch | GHM |
|---|---|
| fence, laws, anchors | `guard.fence`, `claims.laws`, `checks/docs`, `claims.files` (`path:N`) |
| breaker, supervisor, fuse | `breaker.trip`, `loop.repeat`, `loop.cycle`, `paidfuse` |
| trim, trim_quiet, trim_same, bank | the `trim` family |
| negcache, echo | `recall.absent`, `reads.search`, `recall.again` |
| gauge, redlast, doneproof, hedgecheck | `tests.syntax`, `claims.tests`, `lift.decider` |
| res_judicata | `gate.base` skips a tree it has passed; `loop.repeat` stops the third equal call |
| antidote, frames, symbols, atlas, preload | `memory.errors`, `trace.frames`, `defs-map`, `firstlook`, the graph |
| fresh, seal, keepcard, indra | `budget.fresh`, `compact.*` |
| packets, handoff, brief card | `packet.*`, `handoff.*` |
| episodes, capsule of commands | `recipe.bash`, `memory.recipes`, `antigram` |
| speechact, clerk, drift | `dusk.promises`, `owner.todo`, `goal.line` |
| sham, drill, mutants | `guard.canary`, `mutate.flip`, `mutantsGHM.py`, `vaccineGHM.py` |
| router, heldgate, cascade, misroute, local | `route.*`, `route.reflex` |
| firstbad, coedit, harmony, ratchet | `bisect.gallop`, `coupling.git`, `dupes.*`, the budgets |
| rent, census, lungs, pulse, usage | `ghm context rent`, `pulmonologistGHM.py`, `pulseGHM.py`, `usageGHM.py` |
| uptake, insight | `fulluseGHM.py` |

## Left out, and why

| idea | why |
|---|---|
| residency, reads_once, reads_diff, twins, offload | GHM had them (`reads.once`, `reads.outline`, `reads.fence`) and PR 543 took them out the same day: no gain in long jobs |
| polltrap, a wait gate | neural-lace already killed one here; `loop.repeat` covers the harm |
| the slot, one deep-work session a repo | GHM works in worktrees, which lets two work at once |
| certs: run the command a reply names | runs commands out of a model's text |
| prophet: answer calls before they are made | Deck measured its rules: none paid |
| think, per-call effort | no hook can set it |
| a locked, capped log append | measured here: 8 processes writing 3,200 lines at once lost none. `hookkit`'s own error log lost 21 of 40 in the same test; it keeps only 50 and is read as a sample, so it stays |
| turnmeter, offer, scaffold, planfirst | a line in every session for what a session does anyway; `flow.split` and `timebox` exist |
| transpose, tactics, cells, knot | commands a session has to learn first; it writes the script itself |
| Deck's desktop, phone, runner, flows and triggers | another product's surface; workflows are built separately |
