type: spec (one card a candidate)
status: open (written 2026-11-24 by the cloud session 012R3CnbtbPEs4rbj72hDWAE from ticket 18; four pieces built, see "Built so far"; none has a bench row)
blocked-by: 18

# The hundred cards: one row a candidate stackable

Ticket 18 asks for a one-card spec for each of 100 candidates, built in waves of ten, each wave proven or cut
before the next. This page is those cards. Nothing here is measured: every floor and kill test is written
before any test, as ticket 18 requires ("How a stackable is proven", 2).

## How to read a card

- **Name**: `<family>.<name>`, the folder `loadout/kits/<family>/<family>.<name>/`. Every family is one that
  exists or one of the eight Max agreed to (index, recall, route, budget, lab, ledger, sleep, lift).
- **W**: the wave it is built in (1 to 10).
- **Asks**: the one question it answers.
- **Runs**: what it hooks or runs. A hook cannot take out what is already in the context; it can only change
  what enters. Cards that sound like eviction say what they really do.
- **Cost**: what every session pays (bytes at start, hook runs). "0 at start" means nothing is read before
  someone types.
- **Rests on**: F = finding of ticket 18 (1-12), S = source of ticket 18 (1-22), T16 = row of ticket 16's
  catalog, Sys = system of ticket 18 (1-10), A = language assignment of ticket 18 (1-12), or a bred child's name.
- **Floor**: what must not get worse, by how much at most, on which task. A saver's floor is on right answers;
  a lift's floor is on cost; a measure's floor is on its own error.
- **Dies if**: its kill test. The verdict on cost is always `benchGHM.py --rent` over at least three runs a side.

"Wide task" = `read-task/wide-exam.toml`. "Long task" = the long fable task that must be written first (below).
"Blind set" = frozen questions written by someone other than the piece's author (finding 12).

## Before wave 1: two things that are not stackables and are owed first

| What | Why | Done when |
|---|---|---|
| Long tasks for fable | every task today runs 2 to 6 minutes and compacts at most once; ticket 18 asks for long screenings on fable | a sheet with many changes in one session, several compactions, a /clear and a resume, questions asked late about things read early; its hidden grade passes a reference solution and fails the committed repo |
| Tasks with headroom | on the wide task every arm is right, so no lift and no loss can show | a sheet bare gets right about 3 times in 10, scored by how many of its checks pass, not pass or fail |

## ledger (11): every test kept, every number tied to its row

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 1 | `ledger.record` | 1 | Is every run kept with what was decided from it? | one command appends a run (arm, task, model, row, transcript path, decision) to a file the repo keeps, indra codebook form; a lock so two benches cannot lose a line | 0 at start; no hook | Max: "Record your tests well"; trap 1 of ticket 18 | 100 of 100 appended rows read back, two writers at once | a row is lost or doubled in the two-writer selftest |
| 2 | `ledger.hookcost` | 1 | What does each piece's hook put into a session, in bytes? | reads a kept transcript; sums hook output a piece | 0; run by hand or by the bench | F8 (docstring numbers on wrong rows) | its sum equals the transcript's hook bytes exactly | it cannot tell two pieces' hooks apart in a stacked repo |
| 3 | `ledger.turns` | 1 | At which turn did a session's cost jump? | reads a transcript's per-turn usage; prints the turn table and the largest jump | 0 | the note under `bintext` (build the plot, not the bisection) | finds a planted bloat turn 10 of 10 | per-turn sums differ from `modelUsage` by over 1% |
| 4 | `ledger.cite` | 2 | Does every number on a page come from a row? | commit check: a number in a wayfinder page or docstring must name its row; the check recomputes it | 0 at start; seconds at commit | `leptcage`; F8 | 10 of 10 planted wrong numbers caught; 0 refusals on pages as committed after they are tagged | tagging the existing pages takes more than one session |
| 5 | `ledger.books` | 2 | Did a preset's pieces buy more than they cost? | per round, two entries a piece (cost, bought) from `--rent`'s rows; a gate line fails a preset worse than bare | 0 | `baladger`; F2, F3 | agrees with `--rent` on every existing row set | it and `--rent` disagree once |
| 6 | `ledger.asof` | 3 | What did we believe at commit X, and which row said so? | script over the ledger and `memory.codebook`'s log | 0 | Sys5; S11 | 20 blind questions on this repo's past decisions: at least the score of reading the tickets, under 10% of the tokens | it scores below ticket reading |
| 7 | `ledger.control` | 3 | Is a saving measured against today's bare? | the bench adds one bare run to every round; savings are restated against it | one bare run a round | `shadol` (a practice, not an invention) | none (it is the control) | bare drifts less between weeks than between runs: then it stays a note, not a piece |
| 8 | `ledger.armed` | 4 | Does a saver act on planted waste and stay quiet on none? | two bench sheets a saver: one built to waste the way it claims to fix, one clean | 0 | `armer` | every saver in a preset has both runs recorded | a saver that acts on the clean session still passes |
| 9 | `ledger.plan` | 4 | What share of the plan did a run take? | reads the status line's limit log before and after a run; adds whole percents to the row | 0 | ticket 17 "not measured: plan usage"; Max: "Our plan weighs Claude usage" | reported only as whole percents, with "not measured" when the log is missing | the log does not exist in the cloud: then PC only, said so |
| 10 | `ledger.warm` | 4 | Did every arm start equally warm? | the bench records cache read and written on request 1 an arm; flags an arm that paid a cold start | 0 | ticket 17 (race-denytools overstated by about $0.10) | flags the known cold row | it flags nothing on the known cold row |
| 11 | `ledger.lapse` | 9 | Which installed pieces no longer have a receipt? | night job: lists pieces whose last RECEIPT is older than N rounds; proposes, never removes | 0 | `ledgeme` | never proposes a piece with a RECEIPT in the last round | it proposes one |

## budget (8): spend made visible and bounded

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 12 | `budget.bill` | 1 | What did a finished session cost by kind of token, and where did the cache break? | script over a transcript | 0 | S1, S2, S4 | total within 1% of `cost_list_usd` on 10 kept rows | over 1% off on any |
| 13 | `budget.meter` | 2 | What will the next turn cost? | Stop hook writes one number to a fixed file under `.claude/` (the price layer's file); a status line shows it | 0 bytes in context; one hook run a turn | S1, S3; Sys3; the price layer | adds no token; within 5% of the next request's billed input on 20 turns | off by more than 5% |
| 14 | `budget.cap` | 2 | Did the task pass its limit? | reads the meter's file; past the limit the Stop hook says so once and names the handbrief | one line, once | family 1 of ticket 18 | never speaks under the limit; right answers unchanged under it | it stops a run under its limit |
| 15 | `budget.band` | 5 | Does routing by price band cut the bill? | under the band nothing; inside it, wide reading is sent to `route.reader`; above it, `compact.seal` | one line on a band change | Sys3; F4; round 1's pattern | long task, 3 runs a side: no right answer lost | bands on does not beat bands off |
| 16 | `budget.helpers` | 5 | What did the helpers cost? | wraps a helper's start: allowance, reply cap and turn limit written into its brief; its spend added beside the lead's row | 0 for the lead | F5; `helpestat` | helper spend in the row within 2% of the helper's own usage | a helper's cost is missing from a row |
| 17 | `budget.tide` | 6 | After the cache ebbed, is a fresh start cheaper than re-reading? | on a prompt after a gap longer than the cache's life: prices both roads, names the cheaper | one line, only after the gap | `tiche`; S1 | planted 70-minute pause: its advice matches the cheaper billed road 3 of 3 | its advice is the dearer road once |
| 18 | `budget.forecast` | 7 | Can a task's spend be predicted from its levers? | script: Max's `stackmodel.js` model in Python; compared with the bench row | 0 | A11 | a miss is recorded as a finding | error over 50% on 10 rows after fitting: it moves to lab |
| 19 | `budget.dispatch` | 8 | Can a script pick the whole loadout before the first request? | reads the task text; applies one preset before the session starts | 0 in session | the preset dispatcher; S2 | its pick is never dearer than lean-long's median on 10 tasks | it is |

## cache (7): the prefix kept byte-stable

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 20 | `cache.lint` | 1 | Does anything that loads at start change between sessions? | check: runs each SessionStart hook twice and diffs; names the line that changed | 0 | S4; T16 row 8; Sys1 | names this repo's known changing line (the RTK start line carries a counter) | it finds nothing on 3 real repos |
| 21 | `cache.probe` | 2 | How much of a start is read from cache across sessions? | bench measure: cached share of request 1, a preset | 0 | ticket 17 (start cached by an earlier run) | equals the row's own counts | none: a measure |
| 22 | `cache.static` | 2 | Do headless runs still carry per-machine text? | sets the exclude-dynamic-sections switch for the repo's own one-shot calls | 0 | T16 row 5 (-1,234 tokens, probe) | the judge's answers unchanged on its selftest | start tokens do not fall |
| 23 | `cache.order` | 3 | Does stable text sit before changing text at start? | orders the repo's SessionStart hooks: byte-stable first | 0 | S4, S2 | every hook still runs; same text, new order | cached share of the start does not rise over 5 sessions |
| 24 | `cache.edit` | 3 | Is a file loaded at start about to be edited mid-task? | PreToolUse on Edit, Write and shell: one warning naming the price | 0 unless it fires | T16 row 10 | never blocks; warns only on files that load at start | it warns on a file that does not load at start |
| 25 | `cache.price` | 6 | What does breaking the warm cache cost, in dollars, now? | before /compact, a model switch or a tool-list change: the price from `budget.meter` | one line at the decision | `cachekeet` | price within 10% of what the next request then bills | off by more than 10% |
| 26 | `cache.same` | 6 | Did the tool list change since the last session here? | SessionStart: hash of tools, servers and plugins against the last one; one line only on a change | one hook run; 0 bytes when equal | S2 | byte-stable when nothing changed | it speaks when nothing changed |

## route (7): which model does which step

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 27 | `route.reader` | 3 | Does handing wide reading to one cheap helper pay? | counts files read through any tool, the shell included; past N says "hand it to the helper"; the helper is `fractal.herdr`'s | one line past N | F4, F1, F5 | the 29-installer question: same 29 answers; helper cost counted | lead plus helper is not cheaper 3 of 3 |
| 28 | `route.card` | 4 | Is a patch to the card index a better return than prose? | the helper returns a patch to `fractal`'s cards; a script applies it | 0 at start | `calper` | the lead answers the same questions from the patched index | the lead re-reads a file the patch covered |
| 29 | `route.proof` | 5 | Can a lead trust a card without re-reading? | each card line is marked `saw` or `recall` with a receipt; a hook checks receipts against the helper's log and refuses a failing card | one script run a card | Sys4; A5 | planted false claim acted on less often with the check than without, 10 trials | no difference |
| 30 | `route.commit` | 5 | Does a failed card cost the lead nothing? | the card is checked outside the lead; only a passing card is shown | 0 for a refused card | `colper` | lead tokens spent on cards later found false: 0 | a refused card's text reaches the lead |
| 31 | `route.pool` | 6 | Do several helpers over subtrees beat one? | script: one helper a subtree, one merged card | 0 at start | F4 | same answers as one helper | total billed is not lower than one helper, 3 runs |
| 32 | `route.life` | 6 | Do helper calls stay inside the helper's 5-minute cache? | the helper script batches its questions into one run; reports gaps over 5 minutes | 0 | S2 | none lost | helper cache reads do not rise |
| 33 | `route.bargain` | 7 | Is a fable lead with haiku helpers as right as opus alone, for less? | bench arms on the long task and the headroom task | bench cost only | Max's answer 1 | no significant drop: right-answer rate not below opus alone | it is below |

## index (9): search structures built by code (Rust where a hot path pays, Python fallback always)

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 34 | `index.count` | 1 | How many real tokens is this text? | script: the real counter where reachable, a fitted local estimate otherwise, and it says which | 0 | F11 | local estimate within 3% of the real count on 50 files, or it refuses to estimate | over 3% |
| 35 | `index.hash` | 2 | Which files changed since they were last digested? | program: content hash a file, kept in one small file; Rust, Python fallback | 0 at start | restic's design; `bloon`'s second half | same answer as the fallback on a real repo | Rust is not at least 5x the fallback |
| 36 | `index.trigram` | 3 | Where is this substring, with no model and no re-read? | program: positional trigram index, lookup by the two rarest trigrams; built at session end | 0 at start; index about 3x the corpus on disk | S20, S22; Sys2, Sys6 | every hit `grep -F` finds, it finds | Rust lookup is not at least 5x the fallback |
| 37 | `index.defs` | 3 | Can a parser-built map of definitions fit a token budget? | script: definitions ranked by how often they are referred to, cut to N tokens | 0 unless a preset shows it | S21 | finds what graphify's map finds on 20 names | more start tokens than graphify's map for the same finds |
| 38 | `index.chunk` | 4 | Can output be stored once by content? | program: content-defined cuts, chunks kept by hash | 0 at start | restic; Sys2; `chumpointer` | a one-line edit re-stores under 10% of a file | it re-stores more |
| 39 | `index.sessions` | 4 | Where did a past session see that line? | trigram index over kept transcripts and the chunk store | 0 at start | Sys2 | a line seen 30 turns earlier found exactly, 20 of 20 | under 20 of 20 |
| 40 | `index.bloom` | 5 | Has this exact content been in the context already? | PostToolUse on every tool: a few kilobytes, no copy kept | one hook run a call | `bloon` | stated false "seen" rate under 1%, measured | over 1% |
| 41 | `index.bits` | 7 | Do one-bit codes rerank a shortlist well enough? | program: sign codes of hashed features, compared by bit counts; first bits usable alone | 0 at start | S16, S17; Sys6 | blind set: not below the trigram shortlist alone | below it |
| 42 | `index.finder` | 8 | Can one finder stand in for every list at start? | one index over tools, skills, pieces and memory sections; a start that lists only the finder | start falls; one call a find | Sys9; S9 | right item found 18 of 20 tasks | under 18, or start tokens do not fall |

## recall (9): answering from stored context

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 43 | `recall.blind` | 2 | Is a recall piece judged fairly? | bench mode: frozen questions by another author, paired comparison, a tie reported as a tie | 0 | F12 | none: the measure | a piece's author wrote its questions |
| 44 | `recall.focus` | 4 | Does a small context built per question match the whole memory? | UserPromptSubmit: longrun's `focus.py` over the memory files; at most 1,500 tokens added last | one script run a prompt | A3; F12; Sys1 | blind set: at most 1 answer below the whole memory in 36 | 2 or more below |
| 45 | `recall.edges` | 4 | Does best-first-and-last packing help? | the packer `recall.focus` uses: best passages at both ends, the single best repeated | the repeated passage's tokens | S6; `edgecus` | blind set: not below best-first | not above best-first |
| 46 | `recall.situate` | 5 | Does a situating line a chunk cut misses? | index build: each chunk gets path, heading chain and definition name, by code | index bytes | S13 | blind set: fewer misses than bare chunks | not fewer |
| 47 | `recall.page` | 5 | Can the right detail section be paged in with no trigger written by hand? | UserPromptSubmit: index of indra L2 sections built by code; the matching section is added | one section, on a match | A1; `indram` | blind set: not below loading all of L2 | below |
| 48 | `recall.antigram` | 6 | Can a past mistake be recognised without loading every lesson? | PreToolUse on the shell: rare-trigram signature of each incident's command; the lesson only on a match | 0 at start; ms a call | `antigram` | `--incidents`: every incident a loaded lesson catches | misses one |
| 49 | `recall.hop` | 7 | Does a graph walk answer two-step questions in one step? | script: Personalized PageRank over graphify's graph and memory links | 0 at start | S14 | blind two-step questions: not below iterated search | below |
| 50 | `recall.sugram` | 8 | Can notes be stored short and found by their long meaning? | notes kept in sutra; the index holds the expanded words | 0 at start | `sugram`; Sys7 | blind set: not below indexing plain notes | below |
| 51 | `recall.captime` | 9 | Do answers to a folder's most-asked questions belong on its card? | night job: counts questions per folder from transcripts; writes the top answers to the card | card bytes grow, capped | `captime` | cards stay under their byte cap | the same questions are still asked |

## memory (7) and skills (2): what outlives a session

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 52 | `memory.indra` | 1 | Is a memory file really in indra form? | check: L0, L1 with ids, one current value a fact, `was ... until DATE because WHY` | 0 at start | A1 | passes `TESTS.md` as committed; fails 10 of 10 planted faults | a planted fault passes |
| 53 | `memory.tiers` | 2 | Do L0 and L1 alone, byte-stable, carry a session? | SessionStart: loads L0 and L1 under a byte budget, same bytes all session | the two tiers' bytes | S10; Sys1 | blind set with `recall.page`: not below the whole file | below |
| 54 | `memory.codebook` | 3 | Can "as of DATE" be answered with no model? | script over indra's codebook form: L1 table, L2 change log | 0 | A2 | 20 of 20 on dated questions with known answers | under 20 |
| 55 | `memory.clock` | 3 | Does a fact know the commit it became true at? | writer stamps each fact with born-at and superseded-at commits | a few bytes a fact | commit-clock memory; S11 | every stamp is a real commit | a stamp names no commit |
| 56 | `memory.cloud` | 4 | Does memory survive a cloud session? | Stop: memory written inside the repo, where the layout allows; says what is not yet committed | one line when uncommitted | F10 | never commits or pushes by itself | memory is lost in a fresh clone |
| 57 | `memory.graded` | 6 | Can a line marked S0 be trusted without re-reading? | check: each memory line carries a grade and its proof | a few bytes a line | T16 row 37 | every S0 line's proof resolves | an S0 line with a dead proof passes |
| 58 | `memory.boxes` | 8 | Can the start tune itself from use? | Leitner boxes: a fact re-derived moves to box 1; one loaded and unused sinks | start bytes change by use | `leidout`; T16 row 40 | re-derivations over 10 sessions do not rise | start tokens do not fall |
| 59 | `skills.scoped` | 2 | Can other people's rule files load only when their files are touched? | converts a rule file with `globs` (Cursor `.mdc`) to a path-scoped rule | 0 at start; the rule's bytes on first touch | T16 row 7; `fractal.rules` does it for cards | a rule with no globs is refused, not loaded always | a rule loads before its files are touched |
| 60 | `skills.find` | 6 | Which three library skills does this repo's work need? | the librarian's `find.py` picks them from the repo's own words | three names at start | A12 | refuses without the library | the picks are never used over 10 sessions |

## trim (9) and tools (4): what enters the context

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 61 | `trim.shell` | 2 | Can a whole-file read through the shell be answered with an outline? | PostToolUse on the shell: `cat` or a whole `sed -n` of a big file returns outline and line ranges | one hook run a shell call | F1 | wide task on sonnet: right 3 of 3 | adds a turn on average |
| 62 | `trim.quiet` | 3 | Do the repo's own commands print one line when they pass? | a wrapper for tests, lint and the gate: one line each on pass, evidence on fail | 0 at start | S8; T16 row 30 | a failure's evidence is whole | a failure is hidden |
| 63 | `trim.chunk` | 4 | Is a repeated output just a pointer? | PostToolUse, every tool: large output stored by hash (`index.chunk`); a repeat is "seen above as X" | one hook run a call | Sys2; `chumpointer` | long task: right answers equal | re-reads rise |
| 64 | `trim.diff` | 4 | Does a changed file re-enter as its diff? | on a re-read of a changed file: the diff against the stored copy | one hook run a read | T16 row 15; Sys2 | edits after a diff-read still apply first time | an edit fails for a stale anchor |
| 65 | `trim.rare` | 7 | Are near-identical outputs one output? | outputs sharing their rarest trigrams: only the diff enters | one hook run a call | `trigrare` | no line the model later needed was withheld | one was |
| 66 | `trim.promote` | 7 | Should an output asked for twice become a kept note? | a pointer opened twice is distilled to a note by code | 0 at start | `corbage` (what Pichay leaves) | the note holds every line that was asked for | a third open still happens |
| 67 | `trim.sutra` | 5 | Can sutra be applied by code to what Claude writes for Claude? | a filter on packets, briefs and cards; never on what the owner reads | 0 | A7; F11 | a fresh reader recovers every fact of 20 packets | one fact lost |
| 68 | `trim.surity` | 5 | Can a reader catch its own misreading of a short note? | a check line made by code: count of decisions, sum of numbers, negations listed | one line a note | `surity` | planted misreadings caught more often than plain sutra | not more often |
| 69 | `trim.codebook` | 8 | Do deltas against a shared codebook beat plain sutra? | the project's terms loaded once in the cached prefix; a checker refuses a term it lacks | the codebook's bytes at start | A8; Sys7; the codebook layer | 20 packets recovered by a fresh reader | real tokens not below plain sutra |
| 70 | `tools.connectors` | 2 | Do unused connectors leave the start? | denies the claude.ai connectors a repo never called | start falls | T16 row 4 | a connector called in the last 20 sessions is never cut | start tokens do not fall |
| 71 | `tools.unused` | 3 | Can the miner's candidates be cut safely? | applies `benchGHM.py --unused`'s list as deny rules | start falls | T16 row 48 | ToolSearch is never cut; a tool called in the last 20 sessions is never cut | a refusal for a cut tool appears in 10 sessions |
| 72 | `tools.script` | 6 | Is a repeated job one script? | PostToolUse: after N like calls in a row, one line says "write one script" | one line, once | T16 row 29; S9 | never blocks | turns do not fall on a repetitive task |
| 73 | `tools.ondemand` | 8 | Can tool definitions be read on demand? | a server's tools behind one command that lists and calls them | start falls | S9; Sys9 | the right tool is still found 18 of 20 | under 18 |

## packet (5) and compact (2): what crosses a /clear or a summary

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 74 | `packet.handbrief` | 1 | Does a packet held to 600 tokens resume as well? | the state packet in ops-lean's handbrief shape, cut by code, with the keyword fix ("closed", "never") | at most 600 tokens after a /clear | A4; Sys8 | resume task: right as often as `packet.state` | session 2 costs more than with `packet.state` |
| 75 | `packet.fix` | 3 | Is a fix and a heading enough to resume? | stores the last fix (commit, passing tests) and the next three moves; the resuming session runs one command | under 200 tokens | `reckonit` | resume task: right 3 of 3 | session 2 takes more turns than with the handbrief |
| 76 | `packet.delta` | 5 | Can handoffs be a chain of deltas? | each handoff covers a commit range; read from the tail | the last delta only | `datepacket` | a question about an old delta is answered from the chain | it is not |
| 77 | `packet.receipts` | 5 | Is every handoff line tied to a logged command? | a check before the next session trusts the packet | one script run at start | `receipacket` | 10 of 10 planted false lines refused | one passes |
| 78 | `packet.pair` | 9 | Do two handoffs made apart catch what one misses? | one by code, one by a small model; only the lines where they differ are checked | the second handoff's cost | `raiff` | false lines caught more than one handoff checked against the repo | not more |
| 79 | `compact.probe` | 2 | What can a session not recall after a summary? | bench: plants coded facts early, asks after compaction | bench cost only | Max: "measured by what a session can and can not recall post summary" | none: the measure | scores do not differ between any two settings |
| 80 | `compact.seal` | 5 | Is a sealed handbrief and a /clear cheaper than compaction? | above the band: writes the handbrief and tells the owner to /clear | one line | Sys3; T16 row 12 | long task: recall of early facts not below compaction | billed total not lower |

## sleep (5): work done when nobody waits

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 81 | `sleep.runner` | 4 | Can end-of-session jobs share one runner? | SessionEnd: runs the jobs pieces registered, in order, with a time limit; says what is uncommitted | 0 at start | Sys8; the night layer | a failing job stops no session from ending | it delays a session's end past its limit |
| 82 | `sleep.index` | 4 | Are the indexes fresh at the next start? | night job: rebuilds `index.trigram` and `index.defs` for changed files only | 0 at start | Sys8; S12 | index equals a full rebuild | it differs |
| 83 | `sleep.answers` | 6 | Can the questions every start asks be answered before it? | night job: branch, last commit, failing tests, what changed, in a card under 300 tokens | under 300 tokens at start | S12 | the card is true at the next start, or says it is stale | start turns do not fall |
| 84 | `sleep.digest` | 7 | Can a session be folded into memory by code? | night job: files touched, commands, tests, decisions into the tiers and the ledger | 0 at start | Sys8; S12 | `memory.indra` still passes | it writes a second value for a fact |
| 85 | `sleep.evolve` | 9 | Can a handoff be bred for score a token? | night job: handoff variants scored by a cheap fresh reader on held-out questions | the reader's cost, reported | `sleeptif` | the kept variant scores at least the first | it does not beat `packet.handbrief` |

## lift (7): quality raised for little usage (floor is on cost)

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 86 | `lift.keeper` | 1 | Does every grade still have exactly one right answer? | a reference solution a task; one command reruns them; a gate line stops a batch | 0 for sessions | Sys10; F6, F9 | replays the `+` ambiguity and catches it | it does not catch it |
| 87 | `lift.cage` | 3 | Does the final report pass a claim check? | Stop: receipt-cage's `cage.py` on the last reply | one script run a reply | A6; Sys4 | at most 5% added cost | right-answer rate on the headroom task does not rise (its script missed 67% of one kind: said wherever it is named) |
| 88 | `lift.changed` | 4 | Were the tests of the changed files run before "done"? | Stop: runs only the tests that import what changed | test time | family 10 of ticket 18 | at most 10% added cost | no rise on the headroom task |
| 89 | `lift.decider` | 5 | Was the cheapest falsifying test named first? | UserPromptSubmit asks for it; Stop checks it ran | two lines | T16 row 31 | at most 5% added cost | no rise |
| 90 | `lift.second` | 6 | Does a second cheap reader on the diff catch faults? | Stop: the repo's one small-model call (`ask()` of the judge) on the diff only | one small call, reported | F8 | at most 10% added cost, helper included | no rise |
| 91 | `lift.reply` | 7 | Is what the owner reads short, plain and labelled? | Stop: length of the reply, and whether each code line says where it runs | one script run | ticket 17 "not measured: what Max has to read"; trap 6 of ticket 18 | never blocks more than once a reply | it flags a reply that is labelled |
| 92 | `lift.floor` | 7 | Does every piece state its floor before it is tested? | check: a piece's docstring names floor and kill test; the bench refuses an arm without | 0 | Max's answer 2 | passes every piece built from this page | it passes a piece with no floor |

## lab (8): straight experiments; none enters a preset without a receipt

| # | Name | W | Asks | Runs | Cost | Rests on | Floor | Dies if |
|---|---|---|---|---|---|---|---|---|
| 93 | `lab.glyph` | 8 | Does bulk reference prose pay as images? | a check holds it under 2.5 text tokens an image token | image tokens | A10; S19; F11 | digits and names read back exactly on 20 samples | one misread |
| 94 | `lab.lex` | 8 | Does a coined word recover its meaning? | LEX words as pointers for states described at length | the glossary's bytes | A9 | a fresh reader recovers every word's meaning | one is not recovered |
| 95 | `lab.words` | 9 | Are word-named chunks easier to refer to than hex? | chunk ids from a list of words chosen far apart | 0 | word-named chunks | no two ids confused in 100 references | one confusion |
| 96 | `lab.notation` | 9 | How close to the 40% ceiling does a notation get? | counts candidate notations with the real counter | 0 | F11 | facts recovered by a fresh reader | under 30% saved |
| 97 | `lab.rot` | 9 | At what context size does fable's recall fall? | bench: `compact.probe` at several windows | bench cost only | S5; T16 row 13 | none: a measure | no fall is seen up to the largest window |
| 98 | `lab.escalate` | 10 | Does a cheap start with a hand-off rule pay? | a preset that starts on haiku and hands off on a named failure | hand-off cost | T16 row 34 | headroom task: not below the strong model alone | below |
| 99 | `lab.clear` | 10 | Can stale tool results be cleared in Claude Code at all? | a probe of settings and env, nothing more | 0 | S7; T16 row 22 | none | no switch reaches it: recorded as not reachable |
| 100 | `lab.geo` | 10 | Do tree coordinates find the right card faster? | each card gets its place in the folder tree as a code; nearest cards by tree distance, then bit codes | 0 at start | S15; Poincaré embeddings; Max: "geometric" | blind set: not below `index.finder` | below |

## Built so far (the piece's docstring holds what the card would; `workshop/maps/PIECES.md` lists it)

| Card | Piece | State |
|---|---|---|
| 1 | `ledger.record` | built 2026-11-24; selftest: 100 of 100 rows from two writers at once, and it fails with the lock taken out; took this repo's 128 bench rows |
| 12, 2, 3 | `budget.bill` | built 2026-11-24. Cards 2 (`ledger.hookcost`) and 3 (`ledger.turns`) are folded into it: one transcript reader, not three. Dollars only from prices given: prices fitted from the bench rows were off by up to 28% on sonnet rows, so card 12's floor ("within 1% of `cost_list_usd`") is not met and is replaced by "token sums equal the transcript's" |
| 52 | `memory.indra` | built 2026-11-24; 11 planted faults fail, the indra page's example passes; on real data it found one line of `TESTS.md` out of form (put right) |
| 20 | `cache.lint` | built 2026-11-24; a clock is named, a build-once hook is not. On this repo no start hook changes within a second; RTK's start line is a slow counter, so the lint also compares with its last run. The card's floor ("names the RTK line") is met only by that second comparison |

| 86 | `benchGHM.py --exam <repo> --questions <sheet> --keep` | built 2026-11-24 as a bench command, not a piece: grades live only here. A question's reference is `<id>.reference.patch` beside its sheet (the sheet's text and label do not change). On the wide task: KEEP OK, 11 seconds, no session (untouched: WRONG; with the reference: RIGHT). The reference came from one bare sonnet run (RIGHT, $0.33; its row is in `usage.txt` under the label `wide-exam.toml reference-run`, a set of its own). It caught a real case the same hour: an edit beside `rent()` made the reference stop applying. Not kept yet: references for `wide-resume`, `rent-csv` and the three long-task questions (those need C:/Autotrade.3) |
| 74 | `packet.handbrief` | built 2026-11-24. It goes on top of `packet.state` (refuses without it) and adds one settings value; `packet.state`'s script writes the six-part layout, 1,470 bytes at most. A first build that swapped the hook was refused by the bench ("drops") and redone. No bench row: its floor and kill test need the resume task, three runs a side |

| 34 | `index.count` | built 2026-11-24. `real` counts by one small call a file (good to about 5 tokens). The card's kill test fired on the estimate: fitted on 40 random files of this repo, each left out in turn, worst miss 30.45%, median 3.08% (haiku). So `estimate` refuses here and only `real` counts. 1.87 to 3.23 bytes a token, median 2.445 |
| 14 | `budget.cap` | built 2026-11-24; spoke once over its limit and never under in 2 live headless haiku sessions and at 4 of 4 replayed real Stops; the line costs the model nothing (34,724 vs 34,725 tokens). Reads the transcript through bill.py (helpers once, a /compact's call when the running total holds it), not budget.meter's file. Fixed after a checker: no crash without bill.py, nan limits refused, `--limit` alone warns it speaks only after a run ends |
| 21 | `cache.probe` | built 2026-11-24; read, written and fresh input equal the row's on 3 of 3 real bench rows; six helpers started within 4 s read 0% of their start (381,245 tokens written). Request 1 now from bill.read, one reader shared with ledger.warm |
| 22 | `cache.static` | not built: kill test fired. `--exclude-dynamic-system-prompt-sections` is ignored with `--system-prompt` (1,492 vs 1,493) and saves about 0.3% with the default prompt |
| 17 | `budget.tide` | not built: Claude Code 2.1.331 already offers it (the "Resume this conversation?" dialog with the share a resume uses, `idleCompaction`, `prompt_cache_likely_expired` on SessionStart) |
| 71 | `tools.unused` | built 2026-11-24; an empty-folder start from 39 tools / 39,782 tokens to 8 / 18,472 (-54%, one real haiku start). Never cuts plan-mode, task, message or file-sending tools (after a checker); on /home/user it would cut 22 of 33 offered and never called |
| 61 | `trim.shell` | built 2026-11-24; a cat of every tracked text file over 400 lines: GithubMaster 7 of 7 cut, 331,112 -> 14,404 bytes (23x); brain 236 of 272, 19.8x. Fixed: a `cd DIR && cat` used DIR twice (Claude Code's cwd already holds the cd) |
| 64 | `trim.diff` | built 2026-11-24; every file a commit modified, read before and after: GithubMaster 397 of 510 acted, 7,322,088 -> 879,252 bytes (8.3x), 397 of 397 rebuilt exactly. Fixed: a race between parallel Read hooks (one file a key, os.replace) |
| 62 | `trim.quiet` | built 2026-11-24; brain's 661 passing selftests: 611 acted, 324,868 -> 105,756 bytes (3.1x); 165 failing runs: 0 shortened. Fixed: the selftest now fails without the failure check |
| 10 | `ledger.warm` | built 2026-11-24; three real haiku runs: the first read 0 and wrote 43,035 at request 1, flagged COLD ($0.00988 against $0.00229 for the same answer). Floor not met: the known race-denytools transcript is gone ("not measured") |
| 4 | `ledger.cite` | built 2026-11-24; 26 wayfinder pages: 823 numbers of 3+ digits, 323 one row's alone; 307 tagged, 0 refused; 10 of 10 planted wrong numbers caught. Sums, medians and percents have no row form |
| 89 | `lift.decider` | built 2026-11-24; 193 bytes a prompt; on 7 real transcripts 5 sessions that edited without a falsifier would be sent back once. Fixed: caches and ignored files are no change; backticked, bullet and bold falsifier forms read |
| 88 | `lift.changed` | built 2026-11-24; brain skill-library copy: one test a changed module, median 0.7 s against 24.8 s for all 21. Fixed: commits not yet pushed and `from pkg import mod` are seen |
| 50 | `recall.sugram` | built 2026-11-24; experiment 04's gain did not appear on real notes: right passage first 26 vs 24 plain (72 questions), 27 vs 26 (36 free); in context 28 vs 28 and 26 vs 28 |
| 44 | `recall.focus` | built 2026-11-24; 28/36 vs 31/36 for the whole 79k-token memory (brain handoffs, sonnet judge): kill test met; contexts 1,086 to 1,206 tokens. Fixed: thread-safe, subfolder cwd, BOM and bad input exit 0 |
| 46 | `recall.situate` | built 2026-11-24; 16 misses vs 19 bare on 72 blind questions; 5 one-way, not separable; on today's loadout/ 15 bare, 11 situated |
| 45 | `recall.edges` | not built: experiment 03 found no support for the best passage at both ends |
| 35 | `index.hash` | built 2026-11-24; its list equals `git diff --name-status` on brain and this repo; 0.16 s a check. Fixed: symlinks as links, the record never lists itself, root-anchored. Python only |
| 38 | `index.chunk` | built 2026-11-24; kill test fires over all files: a one-line edit re-stores a median 15.1% (8,209 files); the floor holds from 100 lines (8.3% at 100-199, 4.1% at 500+) |
| 40 | `index.bloom` | built 2026-11-24; counts only. False "seen" 0.297% (2,391 of 805,918 lines), none missed. Fixed: a lock so parallel hooks cannot lose the state |
| 37 | `index.defs` | built 2026-11-24; the 20 defined names real transcripts searched for: graphify's start map 20 of 20 in 6,471 tokens, this map 20 of 20 in 2,375 (37%). Weak ranking on brain |
| 76 | `packet.delta` | built 2026-11-24; the chain's answer equals git's for 187 of 187 files; a fresh haiku session from the start text only found the range 5 of 5 |
| 77 | `packet.receipts` | built 2026-11-24; 0 true lines refused, 10 of 10 planted false lines refused. Fixed: the header line, line order and count are checked; checks transcript lines after a compaction |
| 79 | `compact.probe` | built 2026-11-24; haiku, 20 real files, one run an arm: control 20/20, /compact 5/20, compact.base 5/20, compact.indra 7/20, /clear with packet.state's packet 0/20 (it was not the handbrief: the probe dropped GHM_PACKET; fixed) |
| 80 | `compact.seal` | built 2026-11-24; early facts 0/15 after /compact and after /clear; with re-reading both 20/20, billed $0.0275 against $0.0742. Floor and kill test need the long task, 3 runs a side |

Wave 1 still owed: the two tasks (a long one for fable; one bare fails some of the time). Not built. What was
found while building the keeper, so the next session does not find it again:

- "Asked late about things read early" cannot be done by today's bench: `exam_ask` starts every session with
  `--no-session-persistence`, and a sheet's `resume` is a fresh session (a /clear), not a later turn. The long task
  needs one new thing in `exam()`: follow-up asks sent into the same session (the result event's session id, then
  `--resume`), one usage row a turn, as `resume` already gives one row a phase.
- A shape that uses only real files (Max: "no weak nonapplicable tests"): turn 1 reads a named set of this repo's
  big files and does the wide task's four changes; later turns ask questions whose truth the repo's own code
  computes (the form `recall-exam.toml` already has: `key` and `pick`), about the files read in turn 1; then a
  /clear and a resume that finishes a fifth change. Window 100,000, so it compacts several times.
- Its grade needs a reference kept the keeper's way (`<id>.reference.patch`) before any round is paid for.
- `wide-resume` has the same ask and grade as `wide-four`, so the same patch is its reference; a second copy of
  the file would be a twin. The keeper needs a way to name one patch for two questions without changing a sheet.
- The headroom task (bare right about 3 in 10): no candidate yet. `wide-four` is right every time on sonnet and
  opus. Score by how many of the hidden checks pass, which `exam()` does not record today (only RIGHT or WRONG). The pieces above that change no session (three measures,
one check, the keeper) have nothing for `--rent` to say; their proof is their selftest and the real data named.
`packet.handbrief` does change a session and is not proven until its resume runs exist.

## The waves

| Wave | Cards | Why this order |
|---|---|---|
| 1 | 1, 2, 3, 12, 20, 34, 52, 74, 86, and the two tasks owed above | the ledger first (ticket 18); then what measures, so later waves can be proven |
| 2 | 4, 5, 13, 14, 21, 22, 35, 43, 53, 59, 61, 70, 79 | the price layer's number; the start made smaller and stable; the recall measure |
| 3 | 6, 7, 23, 24, 27, 36, 37, 54, 55, 62, 71, 75, 87 | indexes and the helper route |
| 4 | 8, 9, 10, 28, 38, 39, 44, 45, 56, 63, 64, 81, 82, 88 | the chunk store and recall per question |
| 5 | 15, 16, 29, 30, 40, 46, 47, 67, 68, 76, 77, 80, 89 | the thermostat and the safe relay |
| 6 | 17, 25, 26, 31, 32, 48, 57, 60, 72, 83, 90 | the tide, the immune memory |
| 7 | 18, 33, 41, 49, 65, 66, 84, 91, 92 | the model bargain; search with no model |
| 8 | 19, 42, 50, 58, 69, 73, 93, 94 | one finder; the codebook |
| 9 | 11, 51, 78, 85, 95, 96, 97 | the night layer's later jobs |
| 10 | 98, 99, 100 | lab only |

Waves hold three to fourteen cards, not ten each: a system's parts are built in one wave so it can be tested
whole and with each part left out. A wave is still proven or cut before the next.

## Systems these cards make (each tested whole and with each part left out)

| System of ticket 18 | Cards |
|---|---|
| 1 Memory laid out like a cache | 53, 20, 44, 45 |
| 2 The context as a backup store | 38, 63, 64, 36, 39 |
| 3 The thermostat | 13, 15, 80, 14 |
| 4 Helpers that show their receipts | 28, 29, 30, 87 |
| 5 One ledger for facts and proof | 1, 6, 54, 55 |
| 6 Search with no model | 36, 41, 45 |
| 7 Compression by a shared dictionary | 69, 67, 50 |
| 8 The night shift | 81, 82, 84, 74 |
| 9 One finder | 42, 73, 60 |
| 10 Grades kept like code | 86 |
| An immune memory | 48, 58, 40, 66 |
| Books that must balance | 5, 4, 7, 11 |
| A safe relay | 30, 77, 78, 68, 75 |

45 of the 100 cards are parts of a system (ticket 18 asks for at least 30).

## Max's answers (2026-11-24: "yes to all 3, keep building wave 1")

The three asked: the layer contract below (yes); `skills.scoped` as the reading of the rule files he attached
(yes); long fable screenings started once the long task is written, without asking again (yes).

## What was waiting on Max (answered above; kept for the wording of the contract)

- **The layer contract** (ticket 18: "Propose the contract to Max before building the first one"). Proposed:
  a layer is a role a stack fills at most once, and one file it publishes under `.claude/layers/<role>.json`
  that other pieces may read and only its owner writes. First one: price (`budget.meter`, card 13). Until Max
  says yes, card 13 is built as a plain piece that writes its own file and nothing reads it by contract.
- **`skills.scoped`** (card 59) is this session's reading of the five rule files Max attached with the brief
  (Cursor `.mdc` rules: four with `globs`, one always on; the largest is 39,975 bytes): rule files that should cost nothing until
  their files are touched. He did not say what they were for.
