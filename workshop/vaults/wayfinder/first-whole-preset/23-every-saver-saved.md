type: task
status: closed
blocked-by: none

## Question

Max, 2026-11-25: "Save all our usage savings and memory storage and quality increase techniques the GitHubmaster
sessions ... have devised and used and manifested and considered. So much work is unsaved in repeatable
installable implementable stackables/presets/maps of githubmaster." Then: "read all of them and save the work
that has not been saved."

## Resolution

Read: every note in `handoffs/` and the `perm handoffs` vault under `workshop/vaults/` (18 notes in all), and tickets 01-22 of this map.
Saved:

1. Six branches held work that was on no other branch of master: levers-22, sweet-curie, sleepy-volta,
   busy-meitner, graphify-meaning-storage-design, sleepy-cannon. All six are merged into one branch.
2. 39 pieces were built but named by no preset and no stack, so no command installed them. Five new stacks
   now install 34 of them: `rhythm`, `meters`, `quality`, `memory-lab`, `toolbox`. The bench proves all five
   (`STACKS.md`), and lean-long plus all five reads ALIVE, 0 faults, in the doctor. The other 5 need a
   choice from whoever installs them, so their command is in the table under "One command each" below.
3. This page: every technique, what it measured, and the command that installs it. A technique that nothing
   can install is listed with its reason.

Numbers: "RECEIPT" means every run without the technique cost more than every run with it (the bench's rule).
"n=1" means one run, which is a lead only (bare cost $0.31 one day and $0.75 the next on the same task).
Round 1 of the contest is void (the copies held the hidden test). Its numbers are not used here.

## How to install anything on this page

Every command is run from the GithubMaster folder. `<repo>` is the workspace folder.

| Want | Type |
|---|---|
| the main preset (long, cheap work) | `python loadout/presets/presetGHM.py apply lean-long <repo>` |
| a stack on top of it | `python loadout/applyGHM.py <repo> <stack>` |
| to see what a stack would install first | `python loadout/applyGHM.py <repo> <stack> --plan` |
| to check it all works | `python loadout/doctorGHM.py <repo>` |

Stacks go on top of a preset. A preset is applied whole, and a second preset replaces the first one's steps
and limits.

## 1. Proven: receipts or 5 v 5 (the best things to install)

Max, 2027-01-01: "Follow the tests". So a piece stands here only when the bench's own rows show it saves with nothing else
changed (`python -B workshop/bench/receiptsGHM.py`). Six rows moved to section 2 that day (seven pieces) and one came up from it.
The finder line ("lamp") is no piece the rows name, so they say nothing of it, and it was left where it was.

| Technique | Result | Installed by |
|---|---|---|
| lean-long, the whole preset | clean contest -33% vs bare (RECEIPT); t20 finals $0.739 vs $0.971 (-24%), every run under every bare run, 816 rows | preset `lean-long` |
| race-short, the whole preset | -40% vs bare, 5/5 right, lowest median of the clean contest (RECEIPT) | preset `race-short` (runs nobody watches) |
| heir-all-trimmed | -37% vs bare, 5/5 (RECEIPT) | preset `heir-all-trimmed` |
| heir-start-small | -28% vs bare, 5/5 (RECEIPT) | preset `heir-start-small` |
| race-all (everything at once) | -31% vs bare, 5/5 (RECEIPT) | preset `race-all` |
| one finder line instead of listing skills ("lamp") | -32% median, 5 v 5 haiku (-47% in E6); 60 installed skills cost +21% to +56% | skills.base (no `--skill`: prints the finder line alone; `--library <folder>` where the library is not GithubMaster's own) |
| definitions map | 20/20 names in 2,375 tokens vs the graph map's 6,471; clearly cheaper on 2 of 5 questions, no verdict on the other 3, 14 v 14 haiku, every answer right (RECEIPT, `x-defs-where`) | `index.defs`, now in stack `toolbox` |

## 2. Leads: promising, not yet receipts

The first six rows were in section 1 until 2027-01-01. Their numbers stand; no test that changes the piece alone has
decided it yet.

| Technique | Result | Installed by |
|---|---|---|
| 5-minute cache when nobody pauses | rides in race-short, which is proven as a whole (section 1); alone, 1 or 2 runs a question. With a person who pauses, keep 1 hour: a 5-minute cache would cost 1.261x on 400 of Max's transcripts | piece `cache.keep`, in race-short (runs nobody watches) |
| lean helpers (lean-reader, lean-worker) | 5/5 right, 3,515 vs 22,708 units (-85%), 5 v 5, haiku | piece `subagents.lean`, in lean-long |
| tool cut | start 32,998 -> 16,027 tokens; lean-long without it $0.365 vs $0.213 | piece `tools.lean`, in lean-long |
| cards before files | lean-long $0.16-0.26 every run vs bare $0.36-0.47 every run; haiku input -43% | pieces `fractal.base` + `fractal.rules`, in lean-long |
| the one needed skill installed | -57%, 12/12 right; ties the finder | `skills.lang --skill <name>` |
| recall by question (focus.py) | 30/31 right at 2,675 tokens vs 31/31 at 81,580 (-97%). On Max's 22 brain handoffs it got 28/36 against 31/36, so its own quality floor is NOT met there | piece `recall.focus` (after the first memory note; see stack `memory-lab`) |
| compaction at a 300k window | fired at 271,080; 60/60 recalled; $5.18 vs $5.94 (-12.9%), n=1 | `compact.window`, in lean-long |
| compaction at 70% | race-early -40%, 5/5, ties lean-long | preset `race-early` |
| lead + haiku helper | $0.060 + $0.022 vs $0.206 alone, same 29 answers, n=1 | preset `lead-helpers` |
| fresh start when cheaper (ski rule) | modelled -9% (-5% with helpers); re-priced -17% at a 5m cache, -7% at 1h | `budget.fresh`, now in stack `rhythm` |
| /clear at a mark, handbrief back | early facts 20/20 at $0.0275 vs $0.0742 | `compact.seal`, now in stack `rhythm` |
| effort low / thinking off | -14% median each, 5 v 5 on a short task; the long-task decider has not been run | env only, in no preset (section 6) |
| thinking capped at 1,024 | -7%, ranges overlap | env only |
| sutra for Claude's own notes | race-sutra -24% (3 runs); a roundtrip was 41% shorter with 64/64 facts kept | preset `race-sutra` |
| cross-short-wide, cross-small-proven | -32% and -27%, 3/3 | presets of the same names |
| trim.diff, trim.shell, trim.quiet | 8.3x, 23x and 3.1x fewer bytes; no billed row | preset `ultra-cloud` only (ultra-cloud as a whole cost +46%) |
| tools.unused | start -54% (one start) | preset `ultra-cloud` only |
| graph lookups | 10 lookups: 11.2k vs 31.6k chars (-65%); grep wins on rare names | `graphify.base`, in lean-long |
| tests of changed files only | 0.7 s vs 24.8 s | `lift.changed`, now in stack `quality` |

## 3. Built, nothing measured: now installable (the five new stacks)

| Stack | Pieces | Why it is there |
|---|---|---|
| `rhythm` | goal.line, shutdown.stub, budget.fresh, packet.state, packet.handbrief, compact.window, compact.seal | edges in time (Deep Work): one goal, a shutdown note, a fresh start when cheaper, /clear at a mark. Kept out of `full` by the owner's call (merge 6152384) |
| `meters` | budget.bill, budget.meter, budget.cap, budget.count, index.count, cache.probe, cache.lint, ledger.record, ledger.cite, ledger.warm, compact.probe | instruments: what a session cost, whether a number is true, whether a start breaks the cache |
| `quality` | breaker.trip, loop.cycle, savepoint.prompt, lift.decider, lift.changed, bisect.gallop | stops wasted turns: the same failure 3 times, a file edited back and forth, lost work, an untested change |
| `memory-lab` | memory.base, memory.tiers, memory.indra, memory.clock, memory.changelog (+ recall.focus by hand) | memory found by code, with dates and commits, held to a form |
| `toolbox` | graphify.base, dupes.graph, index.defs, index.hash, index.trigram, index.bloom, index.chunk, trim.same, trim.checkline, skills.cap, route.allowance | code that answers what a model would read for |

One command each (each needs a choice from whoever installs it):

| Piece | Command |
|---|---|
| graphify.cloud (the graph's MCP server on Linux and in cloud sessions) | `python loadout/kits/find/graphify/graphify.cloud/install.py <repo>` |
| tools.connectors (connectors never called: 0 calls in 1,660 transcripts) | `python loadout/kits/limit/tools/tools.connectors/install.py <repo> --deny <server>` or `--all-claude-ai` |
| skills.harness (standing orders in a file, read only when needed) | `python loadout/kits/limit/skills/skills.harness/install.py <repo> --harness <file>` |
| recall.focus | `python loadout/kits/find/recall/recall.focus/install.py <repo>` once `memory/` has a note |
| recall.situate (each section carries where it sits: 16 misses vs 19 on 72 blind questions) | `python loadout/kits/find/recall/recall.situate/install.py <repo>` once `memory/` has a note |
| recall.sugram (terse notes found by the definitions of their coined words: 26 vs 24 of 72) | `python loadout/kits/find/recall/recall.sugram/install.py <repo> --glossary <file>` |

## 4. Rejected: measured to cost more

| Technique | Result |
|---|---|
| caveman, every mode | E3: +47% $ per answered question; ultracave +10% and 7/12 must-say words vs 10/12; megacave +37% |
| terse forms on replies Max reads | sutra +53%, braid +81% $ per answered question |
| skills forced at start, or only listed | did not beat lean-long; 0 Skill calls in 816 turns |
| 60 library skills installed | +21% to +56%; ~136 tokens per listed skill per request |
| reads.once, reads.fence | opus, 3 runs: cost $0.243 and $0.310 |
| graph map at start (race-map) | +67%, n=1, 2 compactions |
| rtk.base alone (race-rtk) | +71%, n=1, 2 compactions; never measured alone inside lean-long |
| packet.delta | +13% vs lean-long, every run at or over its dearest |
| context7, claude-mem, token reducers, other plugins | none beat lean-long; t20-pc about 8% dearer |
| 1-hour cache for subagents | +5.2% |
| prompt caching off | +251% |
| ultra-cloud | +46% vs bare, every run above bare, 9 runs |
| indra-corpus core alone | 11/31 facts (focus: 30/31 at 2,675 tokens) |
| flashcard boxes at start | misses 55% of needed facts |
| long protocol files (49 KB, 55 KB) | +10 and 0 quality at about 2x tokens |
| denying ToolSearch | start 58,533 vs 32,998 tokens |
| maestro skill pickers | 9-16 s per score vs 0.3 s for the finder, no better pick |

## 5. Not built: ideas with a number behind them

| Idea | Number | Where it was found |
|---|---|---|
| concise directory listing (tools.concise) | 6.7x smaller, 84/84 vs 76/84 | 19-small-experiments.md #17 |
| shared codebook for deltas | 69.8% shorter, 90/92 facts | 19-small-experiments.md #10 |
| one glossary line for coined words | 118/120 recovered | 19-small-experiments.md #18 |
| print ruling, goal and promise only when they change | 314 B vs 2,672 B a prompt | perm handoffs 2026-11-17 FACTS L3 |
| helper gets a digest + path, not the text | -79% unless over 78% of helpers read the file | FACTS L4 |
| lazy start map | 12,339 B -> 4,834 B | FACTS L7 |
| trim.pointer with 20 lines of head and tail | 2.7% of cost vs 1.8% (simulated) | 10-where-the-cost-goes.md #9 |
| mask old tool results | 52% cheaper at an equal solve rate (external) | 16-fifty-savers.md #22 |
| one script instead of N tool calls | 150k -> 2k in one external case | 16-fifty-savers.md #29 |
| cold-return guard, read guard that points at a card, replay as a bench tool | none yet | perm handoffs 2026-11-24 replay lab F5-F7 |
| cache.edit (warn before editing a file loaded at start) | none yet | 19-the-hundred-cards.md card 24 |
| the four layers (price, proof, night, codebook) | Max approved the contract | 18-the-stackable-brief.md |
| Max's mined picks (snapshot + addenda handoff, agent count, wc -c gate, read cap + batch nudge) | none yet | 22-loadout/mine-1..3.md |

Hundreds more are listed, unbenched, in `22-loadout/levers.tsv` (483 levers; 464 untested) and the bred families
in `19-the-hundred-cards.md` (route.*, sleep.*, lift.*, ledger.*, budget.*, recall.*, lab.*).

## 6. What only Max can decide (found while reading)

1. lean-long still sets `CAVEMAN_DEFAULT_MODE=ultracave` and needs the context7 plugin, though both measured as
   costs (section 4). Claude's pick: drop both from lean-long. Not changed here: lean-long is Max's preset.
2. compact.base kept 5 of 20 planted facts after a compaction, against 20 of 20 with no compaction
   (19-the-hundred-cards.md card 79). It is in lean-long by judgment.
3. packet.state carried 14 of 32 planted facts against 98 of 104 for notes the model wrote (21-e1). It is in
   lean-long.
4. rtk.base is in lean-long and 64 other presets; its only clean row alone is +71% (n=1).
5. The effort/thinking trio on a long task, 5 v 5, before any of it goes in a preset.
6. A 5-minute cache for interactive sessions (bench says cheaper; a person who pauses says no).
7. Contest round 2 (paused on Max's word, 2026-11-24) and its rule 6 deletions.
8. Whether the `rhythm` pieces join `full`.

## Sources

the `perm handoffs` vault under `workshop/vaults/` (17 notes), `handoffs/2026-11-24_0959_30078c92_handoff.md`, tickets 01-22
of this map with `TESTS.md`, `REPEAT.md` and `22-loadout/levers.tsv`, and each piece's own docstring. Every number
above is copied from one of them. None was measured again for this page.
