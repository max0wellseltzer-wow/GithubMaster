# What the soup has formed, and what it could form inside the brain (2026-11-05, cloud session 012R3CnZ)

Max asked: study the soup for structures, useful or fascinating to him or to AIs, that could start to form inside the brain; then help it start and finish making many of them, in the most useful-to-humans way; birth does not matter, everything fits in the soup; and make the brain seven times more useful to Autotrade without taking anything away.

MEASURED means computed from the soup's files by `structures.py` (beside this note) or by `brain/structures/*.py`. Everything else is marked as a reading. Nothing outside `brain/structures/` and this folder was changed. No rule text was touched.

## 1. What is already there (MEASURED)

| what | number |
|---|---|
| candidates born and decided | 1,047 (568 kept, 478 dead, 1 piled), $20.21 |
| soup-born skills on disk | 677; 611 carry a shell command; 265 say in their own words that they change nothing |
| ever run before today | 72 of 677 |
| judged by | automated Sonnet pairs 665; a living Claude 12 |
| deaths that were duplicates | 324 of 478; where the judge named the twin, 20 of 24 twins were themselves soup-born |
| keep rate by hundred, wave 1 | 0.72 0.69 0.63 0.56 0.57 0.46 0.48 0.48 0.53 0.68 (recovered only after new objects or a new recipe) |
| living judge | 12 kept of 82 |
| kept skills aimed at the soup's own folder | 30 |
| skills naming a soup-born parent | 415 of 677 (parents are writer-declared) |

**The shapes it took.** Name tails: check 45, census 27, count 27, ledger 23, gap 20, audit 16, crucible 12, cage 9. Name heads: errata 44, lineage 15, handoff 15, ledger 14, packet 13. Objects with 9 or more kept skills: one handoff note, the payback audit, LEARNING_LIMITS, token-cuts, the soup's own findings, pilot result and ledger, tests.json, the colosseum results, tv-core/progress.txt, tv-blend/errata.md, one mindpack packet. The hub files most skills read: DECISIONS.md and tv-tests/tests.json (18 each), tv-core/progress.txt (17), tv-exec/limits.toml (14), writer.chain, the errata files.

**Readings from those numbers.**
- The soup made one species in many colours: read one file, count something, print it, change nothing. The living judge killed exactly that form ("a tail and a wc with a refusal attached"). No kept skill writes a row another skill reads; none runs another skill. The food web is a star, not a web: every organism grazes the same pasture and none eats another.
- It converges on itself: the twins behind duplicate deaths are mostly its own earlier children, so a fixed object pool is grazed down at about five keep-rate points per hundred candidates until the objects change. Max turning it at source files (recipes 7 and 8) is the right lever by the soup's own record.
- Its most fascinating kept skills (fascinating 5 by the judges) are the ones that name a field a record never carries: `errata-introduction-lag` (how long a fault lived), `packet-sleep-gap` (how long a packet slept), `organism-chain-who-gap` (who classified), `nightly-failed-zero-errata`, `alerts-compaction-flip-test`, `graveyard-shuffle-null`. The soup is best at seeing negative space.
- Three arrivals at one hole: `shared/organism.chain.jsonl` lists `error_half_life` as "not in record" because errata never say when a fault entered; the soup bred `errata-introduction-lag` from the same gap without reading that chain; card GT518 then measured it on tv-screener (67 of 88 entries say neither when the fault entered nor what check caught it). The errata files in this checkout say the same: 0 of 103 entries state when the fault entered.
- The only soup children that have lived in Autotrade are the five that became plan cards GT516-GT519 and ran for real (`brain/library/2026-11-02_gt516-525-results.md`): GT517 found the nights the bus never recorded, GT518 found the missing introduction dates. Use made them real; judging did not.

## 2. What was built today: brain/structures/ (MEASURED, regenerable)

Sixteen structures (eleven in the first pass, five more in the second), each one script that reads everything and writes only its own page, over the whole library of 2,492 skills (birth is a column). Map and kill lines: `brain/structures/README.md`. Regenerate: `python -I brain/structures/make_all.py`.

| structure | first result |
|---|---|
| ORGANS: files the library is aimed at | 506 files; 65 carry 8 or more skills; 290 are not in the cloud checkout (submodules, data) |
| SPECIES: area x form grid | count 1,281, compare 467, read 436, compare-dates 174, predict 92, write 24, plant 10, run-other 8; 49 empty cells named as birth targets |
| FAMILIES: near-duplicates by job | 35 families at word overlap 0.45, proposals only, none mixing soup-born and older (the soup writes in its own dialect) |
| ERRATA: the immune memory | 5 errata files here, 103 entries, 0 say when the fault entered, 48 name a check; one field proposed |
| CARDS_TO_SKILLS: a skill lead per plan card | 526 cards; 135 have a brain note naming them, 391 have no memory in the brain beyond the plan |
| RUNS: the run ledger | 1,649 read-only commands from 1,131 skills executed under a strict allowlist: FOUND 526, NOT-HERE 361, ERROR 101, EMPTY 61, UNSAFE 600. 430 skills fired for the first time; 72 had ever been run before |
| FOR_AUTOTRADE: one section per project | 15 projects: hotspots, errata, skills aimed, cards naming it, handoff lines, run results |
| HIDDEN_LINKS | 220 "something is missing" sentences from brain notes, errata, organism.chain and soup skills; 11 groups where sources share rare terms and never cite each other |
| CONSTITUTION_DRAFT | 8 laws with their numbers and what overturns each; proposals only |
| DORMANT | 3 empty chains and 1 one-row chain in shared/, 12 idea notes no session opened, 321 runnable skills never run |
| KEYSTONES: lineage as a graph | 1,523 births, 918 parents; skill-maestro 61 children, chain-query 36; Max's `_lineage.md` and the skill ledger share no name |
| REPAIRS | 59 broken commands after the template fix, grouped by cause: 29 nonzero exits, 14 relative scripts/ paths, 12 Windows paths, 6 malformed flags |
| FINDINGS | 497 run-ledger hits from skills that promised a gap or mismatch, for a human to mark FINDING, NOISE or NOT-HERE; the first structure that eats another's output |
| DECISIONS_MAP | 202 rulings; 50 cited by no card, skill, note or record (dormant law); D1, D191, D74, D161, D197 most cited |
| HANDOFF_OPEN | 121 owed, open or needs-Max lines across 21 handoffs; 3 that nothing later mentions |
| TESTS_MAP | 6 projects here: every registered check names a file that exists |

**Seven times more useful to Autotrade, as additions only.** A session on a project reads its FOR_AUTOTRADE section (hotspots, errata, skills, cards, handoffs, runs) before searching; an agent taking a card gets three skill leads and the brain notes about it; the errata organ names the one field that would let faults be timed; the run ledger turns 430 skills from text into evidence and lists 101 whose own commands break; the organs table says which files carry checks and which checks have never fired; the species grid says which kinds of check do not exist; the families table says which skills are one skill. Whether that is seven times is Max's to judge after a week of use; the kill line on each page says how it would show as false.

## 3. First inhabitants of the empty cells
Three skills were written into the species grid's thin columns and recorded in the lineage ledger (operator `structures:bud`): `structures-regenerate` (run-other), `findings-triage` (write: a verdict row the digest reads), `errata-entered-field` (the immune field, measured from its zero). None is judged yet.

## 4. The first triage, by this session as a living reader (MEASURED)
Thirty rows of FINDINGS.md read in full, then the two strongest checked against their source files, which overturned both: 2 FINDING, 27 NOISE, 1 NOT-HERE, all recorded in `brain/structures/findings_verdicts.jsonl` (corrections appended, never rewritten). That is 7%, under the digest's own kill line (3 of 20). So the promise-plus-nonempty heuristic is noise, as the page predicted; the next pass should keep only rows whose skill a living judge kept, and every FINDING must be re-read at its source before it is called one. The two that stood: a 3-day silence in the registry chain (2026-10-16 to 10-19), and the catalog's license field empty for 97% of openlibrary items and its url for 99.9% of archive.org items. The two that fell: an "empty" mutation row that is an event row with other keys, and ladder forecasts whose zeros may be real outcomes.

## 5. What could form next, and who decides (readings)

1. **A second trophic level.** The empty columns in SPECIES.md (write, run-other, predict, plant) are the forms the soup never makes. Each needs a place to write; `brain/structures/` is that place today, and `real_runs.txt` is the organ that already exists for it. Max's yes is needed only where a skill writes outside the brain.
2. **The immune system.** Errata plus one field (`entered:`) plus `errata-introduction-lag` plus `hotspots.py` is a loop: detect, remember, time, aim. A writing habit, so his call.
3. **A heartbeat line.** `make_all.py` prints one STRUCTURES line; adding it to `pulse.ps1` is a hook change, so his call.
4. **Two lineages, one.** The brain's `_lineage.md` (what Max loved) and the skill ledger (1,523 births) never meet; recording a bud in both would let the soup learn from what he loved.
5. **The pasture.** The constitution's third law says a fixed object pool is grazed down; DORMANT.md's 321 runnable, never-run skills and ORGANS.md's 290 NOT-HERE files are the next pasture, on the PC where the submodules exist.

## 6. Honest limits
Forms, areas and paths are read by regular expressions; the kill lines say how to test them. The run ledger's FOUND means "printed something", not "found a defect". The judges behind 665 of the 677 soup skills were automated; the living judge kept 15% of what it re-read, so most kept skills are unproven. Submodules and `data/` are absent in the cloud, so everything aimed there is NOT-HERE until `make_all.py` runs on the PC. No skill, chain, rule, note or plan outside this folder and `brain/structures/` was edited.
