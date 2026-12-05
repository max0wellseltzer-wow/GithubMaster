# 21 The usage program: what saves usage over weeks, tested by a session that did not write it

Run under two harnesses: the usage-discovery harness (`brain/protocols/harnesses/discover/usage-discovery.md`, the
math-discovery harness repurposed) gates every claim; the oscillatory stack (`brain/skill-library/oscillatory-stack`)
runs the program as locked cycles, log `brain/ideas/2026-11-24_usage-program.jsonl`. Max, 2026-11-24: "I have a hard
time believing the cave man /skills and many other /skills are not worth keeping long term and have actually been
attempted to synergies with one another by us at any point."

## Why: what was proven, and what never was
Proven (ticket 17, ticket 20 on PR 14): inside ONE long session with nobody reading, lean-long -24% against bare;
caveman (every mode), context7 and 16 plugins cost more; compact.indra ties. Never tested: the horizons where Max's
languages claim their savings (across sessions, a person reading, weeks), and the languages TOGETHER.

## Cycle 1 (locked 2026-11-24T21:11:06Z in brain cb01e82, before any result below was read)
Object: the cheapest unit of memory a fresh session must still use right, scored by a session that did not write it.
Near: the bench's noise floor; a language's break-even session count; the handbrief length knee.

## Wave 1 (running; one ticket each, `21-<id>.md`)
| id | Question | Tripwire |
|---|---|---|
| e0 | how often does noise alone "win" on the bench? | a planted hard output cap must be detected |
| e1 | across two sessions, which memory form (nothing, packet.state, handbrief, indra, sutra, ops-lean, and pairs) is cheapest NET with right answers? | facts only memory can carry |
| e2 | indra-corpus vs focus.py vs reading, and both together, amortised over N sessions | a planted answer in one note |
| e3 | caveman and sutra where they claim: replies a person reads, and the follow-up turns they cause | a planted must-say fact |
| e45 | KERNEL, SPARK, braid, receipt-cage, and pairs: cost per false claim avoided | planted wrong numbers and claims |
| e68 | library skills found on demand vs installed; two maestro versions pricing their picks | the maestro's own case against itself |
| e7 | Max's saved prompts vs a plain ask, and the best one with lean-long | a planted instruction |
| syn | 15+ cross-bred stacks never tried; the top 3 built and run | per preset |
| maestro | the 13 maestro versions installed, named 1-13, on the full library | each selftest |
| preset | the ultracode cloud preset; cycle 3 of the oscillatory tool on measured numbers | hooks fire in a two-repo folder |

## Wave 2 (from three lenses: KERNEL's selection, the discovery harness's yield, oscillatory fire)
| id | Question | Lens |
|---|---|---|
| w-ablate | leave-one-out of each lean-long piece over a multi-session chain: which carry the saving? | selection |
| w-fractal | a depth-priced fractal of cards against a flat memory of equal size; a fact planted at depth 3 by another session; a poisoned parent card | oscillatory F1, F2 |
| w-prefix | the standing prefix at 1, 3, 6, 10, 20 KB: where gains flatten; which stacks fail to load on which model | selection, load canary |
| w-helpers | when does a helper save the lead more than it spends (return size, read size); N helpers merging a planted contradiction | yield (Amdahl), ultracode |
| w-time | idle gaps against 5m/1h cache; compaction timing; the ski-rental point where a fresh start beats going on | yield (renewal, ski rental) |

## Wave 3 (from the factor map, `workshop/maps/FACTORS.md`, 2026-12-04: 715 levers, 672 touched by nothing)
The map's depth-1 table shows where GithubMaster has never looked: of the 23 "model and responses" settings
lean-long sets 2, and the levers that set how much a model thinks were never benched. One preset arm each,
against lean-long, 5 v 5 or more (e0), recall-exam first, then a long task.
| id | Lever (docs' words) | Arm |
|---|---|---|
| l-effort | `effortLevel`: a default effort for models without their own | `lever-effort-low`: SAVES (provisional) -18% |
| l-think | `alwaysThinkingEnabled` false: extended thinking off for every session | not built |
| l-thinkcap | `MAX_THINKING_TOKENS`: a fixed thinking budget | not built |
| l-maxeffort | `maxEffortLevel`: a cap for every model, on every provider | not built |
| l-outcap | `CLAUDE_CODE_MAX_OUTPUT_TOKENS`: the output cap of most requests | not built |
| l-advisor | `advisorModel`: which model answers the advisor tool | not built |
| l-fast | `fastMode`: faster output where available (what it bills is the question) | not built |
Refresh the map after each: `python -B workshop/bench/factorsGHM.py` (`--fetch` when the docs change).

## The meter (single point of failure)
Every result is list price from `modelUsage`. Each verdict is re-ranked under three weightings (list; cache-
discounted; output-heavy). A ranking that flips is reported as a finding about the weighting.

## Kill log (one line per settled question; filled as results arrive, never before)
| id | Bin | Grade | Horizon | Decider |
|---|---|---|---|---|
| e0 | SETTLED (method) | 100 bare sessions, haiku | one session | 3 v 3 calls a false win 11% of the time, 5 v 5 0 of 6: every verdict below 5 v 5 is provisional (`21-e0.md`) |
| e1 | SAVES: any memory; TIE between forms | 3-5 a form, haiku | two sessions | nothing costs 5.5x and is wrong; indra, sutra, ops-lean, and ops-lean+indra+packet.state tie (cheapest s2); packet.state or handbrief alone RUIN: they lose facts (`21-e1.md`) |
| e2 | SAVES: focus.py | 31 questions, 2 runs | N sessions | 30/30 at 2,675 tokens against 81,580 for all notes (-97%); indra-corpus core COSTS (lost 20 answers + the tripwire); synergy never repays its build against focus (`21-e2.md`) |
| e3 | COSTS: every reply language | 3 runs an arm, 4 tasks, tripwires armed | a person reading | caveman +36%, mega +46%, sutra +53%, braid +81% once their load is counted; ultra +10% is noise and loses the must-say fact (`21-e3.md`) |
| e45 | UNDERPOWERED | round 1, haiku | one session | the floor is 0 false claims: the plants were too easy, so no protocol could show a saving; kernel+cage COSTS 3.6x and lost 3 of 7 deliverables (`21-e45.md`) |
| e68 | SAVES: one finder line; COSTS: installing many | 36 rows | every request | the right installed skill -57%, the finder line -47%, but each installed skill adds ~136 tokens to every request; maestro picks no better than the finder (`21-e68.md`) |
| e7 | TIE | 41 runs, one round | one session | every saved prompt inside bare's range; only lean-long moves cost (`21-e7.md`) |
| syn | TIE at best | 3 sets, order rotated | across a session boundary | no cross-bred stack beats lean-long (`21-syn.md`) |
| preset | COSTS | sonnet, 3 runs an arm | one long session | ultra-cloud +46% against bare; lean-long stays the preset (`21-preset.md`) |
| l-effort | SAVES (provisional) | 20 v 20, haiku, recall-exam, 4 rounds, arm order rotated | one short session | effortLevel low against lean-long: median $0.0018 v $0.0022 (-18%), right 20/20 v 19/20, cheaper on 4 of 5 questions, thinking -31%, output -26%; ranges overlap; not yet on a long task or sonnet/opus (usage.txt 2026-12-04T06:5x-07:05) |

Filled 2026-12-04 from each ticket's own results, by the session that ran them; nothing here is new data. Every
row under 5 v 5 is provisional by e0's rule; the open hole stays: a session that did not write these should re-score them.
