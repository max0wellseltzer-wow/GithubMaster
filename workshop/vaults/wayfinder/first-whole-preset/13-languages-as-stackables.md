type: prototype
status: open
blocked-by: 08

## Question

Max's languages and formats as stackables: for memory, recall, saving tokens, and thinking. Each one is tested
before it ships, and the best are fitted into presets.

## The languages (where they live: ticket 08, "Max's saving languages")

BRAID (proof-marked lines: did / saw / sign / told / recall), sutra (terse English plus named-concept pointers),
sutra-glyph (text and tables sent as images), caveman (terse output), indra (layered memory: L0 one line, L1 live
decisions, L2 on demand, an image archive), indra-corpus (a corpus made into a tested indra memory), longrun's
focus.py (a 1-2.5k context built per question), ops-lean (sealed handoffs, handbrief <= 600 tokens, memory
patches), fractal cards (one card per scale of a repo, from the graph, no model), receipt-cage (claims checked by
script). From Max's protocols: the generated STATE_PACKET, the branch ledger's re-entry lines, the rent ledger, the
S0-S3 grades, the decider rule (order 75).

## 22 strategies, by expected saving (judgment; none measured yet)

The rule over all of them: compress what Claude reads and what agents hand each other, never what Max reads.

| # | strategy | use | stackable | kill test |
|---|---|---|---|---|
| 1 | a state packet written by code at Stop and PreCompact (git, failing tests, plan's next item, open lines), STATE_PACKET style, ops-lean's 600-token budget | resume | handoff.packet | task 4: session 2 cost and pass, against a model-written handoff |
| 2 | focus.py builds a small context per question from the sources, verbatim, before the model reads | recall | recall.focus | task 1 tokens and score |
| 3 | notes and docs found by meaning with a local embedding model (skill-maestro's meaning.py, bge-small, CPU): search done by software | recall | recall.meaning | task 1 Read calls |
| 4 | PreCompact writes indra L0 and L1, so a compaction keeps decisions in a few hundred tokens | long work | compact.indra | task 3 pass rate after compaction, cache writes |
| 5 | CLAUDE.md and memory as indra layers: L0 and L1 loaded, L2 by pointer | memory | memory.indra | task 1 with core only vs full |
| 6 | subagents return BRAID lines: short, and each claim marked as seen or recalled | delegation | agents.braid | return size; wrong claims in returns |
| 7 | a branch ledger line for every path left open, with its re-entry state | resume | ledger.branch | task 4 variant: resume without re-deriving |
| 8 | every task names its decider test; the session stops when it passes | stopping | stop.decider | turns after the tests first pass |
| 9 | a fixed glossary of named concepts loaded once at start; cards, notes and briefs point at names | everywhere | lang.glossary | input tokens on task 3; a stable cache prefix |
| 10 | fractal cards written in sutra against the glossary | recall | fractal.sutra | card bytes; task 1 score |
| 11 | receipts: a long tool output saved to a file with a number; the model cites the number instead of reading it again | long work | receipts | re-reads on task 3 |
| 12 | big tables and logs read as images (8.8x on a 25-fact quiz); never for digit-dense precision | reading | glyph.tables | an exact quiz on one table |
| 13 | old sessions archived as indra text plus images (3.7k + 9.2k answered what a 42.7k log did) | memory | memory.archive | a quiz on a past session |
| 14 | memory notes carry S0-S3 grades; start loads only S0 and S1 | memory | memory.graded | tokens loaded; recall of settled facts |
| 15 | lean-worker briefs and returns in ultracave; never Max's replies | delegation | agents.cave | subagent tokens per task |
| 16 | plan cards that list files and red tests, so a session builds from the card (skill-maestro's SKIP verdict) | planning | plan.cards | turns to green |
| 17 | test and build output reduced by code to sutra lines (counts, first failure, path) | reading | trim.tests | cache writes on task 3 |
| 18 | thinking in BRAID marks while planning: verified vs recalled kept apart, fewer wrong turns | thinking | think.braid | wrong claims and retries |
| 19 | a rent ledger from usage.txt: every loaded thing billed against what its arms saved; no receipt, cut | GithubMaster's fat | rent.ledger | pieces with and without a receipt |
| 20 | an incident written once as an antibody line, loaded only when its file is touched (fractal.rules style) | guarding | rules.lazy | start tokens; incidents repeated |
| 21 | a handoff sealed by receipt-cage: every claim in it checked by script before the next session trusts it | resume | handoff.sealed | false claims caught |
| 22 | one language per reader: sutra for Claude, plain for Max, BRAID between agents; a preset says which goes where | all | lang.routing | judged with Max |

Thinking tokens were negligible on the long task (380 to 1,166), so a thinking language is for fewer wrong turns,
not for its own tokens. Strategies 1-4 aim at cache writes, which are most of the cost (ticket 08).
