type: result (wave 3 of ticket 19's primary set, plus Part A of Max's 2026-11-28 decisions)
status: open (13 cards classed; 1 built this round; 7 OPEN with a named decider; no paid run spent)
files: `loadout/kits/limit/budget/budget.meter/`, `loadout/settings_merge.py` (`layer`), `loadout/kits/limit/cache/cache.edit/`, `loadout/presets/use/*.json` (start_bytes), `workshop/bench/benchGHM.py` (`--armer` kill test)

# 24: cards wave 3, and Max's five decisions of 2026-11-28

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

No card in this wave cuts billed tokens by a measured amount against bare. None was run 5 v 5. Every number below comes from a command run in this session, or is quoted with its source file.

## Part A: Max's five decisions
| # | Decision | Done? | Number or reason |
|---|---|---|---|
| 1 | `budget.meter` floor: warm price never more than 10% above the next request's billed input side | done, floor NOT met | `budget_meter.py --check` on this session's transcript (the only one here): 381 pairs, 53 broke it (13.9%), median ratio 0.92, worst 2.92; one model (fable-5-2) |
| 2 | `--armer` kill test replaced | done | benchGHM docstring and ticket 19 (dated line; the 2026-11-24 wording kept) |
| 3 | Layer contract: price layer built, shared reader | done | `budget.meter` writes `.claude/layers/price.json` (state file kept); `settings_merge.layer(repo, role)` with selftest |
| 4 | API key for api.anthropic.com, one real count | not done | `ANTHROPIC_API_KEY` is not set in this shell; nothing was run |
| 5 | start_bytes budgets for `presets/use/` | done, 12 of 12 | measured total plus 20%, rounded to 100; `deep-read` 4,212 (see repairs); presetGHM selftest OK (178 presets) |

## Part B: the 13 cards of wave 3
State before = from ticket 19 "Built so far" and `22-cards.md`. Piece path or why cut. Receipt = the real-data check run for this card.

| Card | Name | State before | Bin now | Piece or why not | Receipt (real data) |
|---|---|---|---|---|---|
| 6 | `ledger.asof` | untouched | SAVES-KNOWN | not built: `memory.changelog` (`asof`) already answers "as of DATE" in the codebook form | its selftest: 20 of 20 dated questions (ticket 19, 002) |
| 7 | `ledger.control` | untouched | OPEN-WITH-DECIDER | not built: a bench change, not a piece. The premise holds: 23 of 56 rounds in `usage.txt` have no bare arm | the kill test (bare drift between days vs runs) cannot run: no sheet+model has bare on 2 days with 3+ runs |
| 23 | `cache.order` | decided (22-cards) | COSTS | not built: measured, saves 0 | 22-cards.md: -0.04% with the exclude switch, 5 v 5 |
| 24 | `cache.edit` | untouched | OPEN-WITH-DECIDER | built: `loadout/kits/limit/cache/cache.edit/` | 15 real Edit and Write calls in this session replayed: 0 named; no CLAUDE.md or rule file in either repo |
| 27 | `route.reader` | untouched | OPEN-WITH-DECIDER | not built: its kill test is a paid helper comparison (3 v 3), not spent. No existing counter nudges a lead, so it is not a rebuild | this session's lead read 7 distinct targets; not enough to set N |
| 36 | `index.trigram` | built (`kits/find/index/`) | OPEN-WITH-DECIDER | no usage row; PIECES.md says "not benched" | none run this round |
| 37 | `index.defs` | built (`kits/find/index/`) | OPEN-WITH-DECIDER | no usage row (the "defs" hits in usage.txt are not arms); ticket 19 has a real-data receipt (20 of 20 names, 2,375 tokens against 6,471) | ticket 19, card 37 |
| 54 | `memory.codebook` | untouched | SAVES-KNOWN | not built: `memory.changelog`'s codebook form and `asof` is the same job | as card 6 |
| 55 | `memory.clock` | built (`kits/remember/memory/`) | OPEN-WITH-DECIDER | no usage row; PIECES.md says "not benched" | none run this round |
| 62 | `trim.quiet` | built | SAVES-KNOWN | built before this round | ticket 19: 324,868 to 105,756 bytes on brain's 611 passing selftests; 20 bench rows (`x+trim.quiet`) in usage.txt |
| 71 | `tools.unused` | built (`kits/limit/tools/`) | OPEN-WITH-DECIDER | no usage row; receipt is one real start (ticket 19: 39 to 8 tools, -54%) | none run this round |
| 75 | `packet.fix` | untouched | SAVES-KNOWN | not built: `packet.handbrief` already holds the last closed commit ("Do not redo"), the tested state and the open moves (`Open`) | `state_packet.py now` on this worktree: shows the task, the git head and the next step; the open list comes from the plan file, which this worktree does not have (so the open part of the handbrief was read from the code, not run) |
| 87 | `lift.cage` | untouched | UNMEASURABLE-AS-STATED | not built: the card runs receipt-cage's `cage.py`, which is fetched from an artifact and is not on this machine; its floor needs headroom tasks, which do not exist yet (ticket 19, "Before any wave") | `find` for `cage.py` on this machine and brain: none |

## The five-bin tally (13 cards)
- SAVES-NEW: 0
- SAVES-KNOWN: 4 (6, 54, 62, 75)
- COSTS: 1 (23)
- UNMEASURABLE-AS-STATED: 1 (87)
- OPEN-WITH-DECIDER: 7 (7, 24, 27, 36, 37, 55, 71)

## Repairs, filed apart (bugs and measurement faults, not levers)
- `benchGHM.py --startgate`: the first run of this round gave `deep-read` 3,803 bytes; four later runs gave 4,212. The cause is not found. The budget was set from the stable 4,212 (5,100), not the outlier. Open.
- Nothing else was repaired here. No bug turned up in the code this round.

## Single point of failure
The meter floor. On the one transcript here, 13.9% of next requests break the 10% floor, and the median is 0.92. The number moves with the model mix and the size of tool results, and only one model family was measured. It is a lead, not a verdict.

## Next decider
Max's call on the price layer: is a floor of 10% over one transcript enough to let any piece act on `.claude/layers/price.json`? The answer decides whether the 13.9% breaks matter. Until then no piece reads it except `settings_merge.layer`'s selftest.
Second: a paid bare run per round for `ledger.control` (about $2 cap), to measure bare drift between days.

## Not verified
- Whether any stack that includes these pieces saves tokens against bare: no 5 v 5 round was run, and no paid run was spent (paid spend: $0.00).
- The meter floor on any transcript other than this session's.
- `cache.edit` on a workspace with a start-loaded file: none exists here.
- `presetGHM` apply on a Windows machine: the start budgets were measured on Linux only.
