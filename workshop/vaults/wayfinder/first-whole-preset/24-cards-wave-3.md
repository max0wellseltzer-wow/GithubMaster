type: result (wave 3 of ticket 19's primary set, plus Part A of Max's 2026-11-28 decisions)
status: open (13 cards classed; 1 built this round; 7 OPEN with a named decider; no paid run spent)
files: `loadout/kits/limit/budget/budget.meter/`, `loadout/settings_merge.py` (`layer`), the piece folder `cache.edit` (removed 2026-11-30: master's `cache.startfile` does the same job), `loadout/presets/use/*.json` (start_bytes), `workshop/bench/benchGHM.py` (`--armer` kill test)

# 24: cards wave 3, and Max's five decisions of 2026-11-28

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

No card in this wave cuts billed tokens by a measured amount against bare. None was run 5 v 5. Every number below comes from a command run in this session, or is quoted with its source file.

## Part A: Max's five decisions
| # | Decision | Done? | Number or reason |
|---|---|---|---|
| 1 | `budget.meter` floor: warm price never more than 10% above the next request's billed input side | done, floor NOT met | `budget_meter.py --check` on this session's transcript (the only one here); recheck 2026-12-04 on this container's 9 transcripts of 20+ lines: 1 usable, 13 of 266 pairs broke (4.9%), see Single point of failure: 381 pairs, 53 broke it (13.9%), median ratio 0.92, worst 2.92; one model (fable-5-2) |
| 2 | `--armer` kill test replaced | done | benchGHM docstring and ticket 19 (dated line; the 2026-11-24 wording kept) |
| 3 | Layer contract: price layer built, shared reader | done | `budget.meter` writes `.claude/layers/price.json` (state file kept); `settings_merge.layer(repo, role)` with selftest |
| 4 | API key for api.anthropic.com, one real count | not done | `ANTHROPIC_API_KEY` is not set in this shell; nothing was run |
| 5 | start_bytes budgets for `presets/use/` | done, 10 of 10 (2026-12-04; the earlier '12 of 12' was false: none carried the key) | `"start_bytes"` = highest measured +20%, rounded up to 100: deep-read 5,100 (4,242), lean-bone 1,900 (1,515), lean-deep 1,800 (1,459), lean-lang 3,400 (2,814), lean-long 1,900 (1,514), lean-short 1,900 (1,515), lean-skeleton 1,800 (1,497), ship-guarded 1,700 (1,392), solo-recall 1,600 (1,293), sure-quality 2,500 (2,015). `--startgate` is not stable: 7 of 10 presets measured two values about 375 bytes apart across runs (e.g. lean-long 1,139 and 1,514), so each budget uses the high one; cause not found. presetGHM selftest OK (200 presets) |

## Part B: the 13 cards of wave 3
State before = from ticket 19 "Built so far" and `22-cards.md`. Piece path or why cut. Receipt = the real-data check run for this card.

| Card | Name | State before | Bin now | Piece or why not | Receipt (real data) |
|---|---|---|---|---|---|
| 6 | `ledger.asof` | untouched | SAVES-KNOWN | not built: `memory.changelog` (`asof`) already answers "as of DATE" in the codebook form | its selftest: 20 of 20 dated questions (ticket 19, 002) |
| 7 | `ledger.control` | untouched | OPEN-WITH-DECIDER | not built: a bench change, not a piece. The premise holds: 23 of 56 rounds in `usage.txt` have no bare arm | the kill test (bare drift between days vs runs) cannot run: no sheet+model has bare on 2 days with 3+ runs |
| 23 | `cache.order` | decided (22-cards) | COSTS | not built: measured, saves 0 | 22-cards.md: -0.04% with the exclude switch, 5 v 5 |
| 24 | `cache.edit` | untouched | OPEN-WITH-DECIDER | built: the piece folder `cache.edit` (removed 2026-11-30: master's `cache.startfile` does the same job) | 15 real Edit and Write calls in this session replayed: 0 named; no CLAUDE.md or rule file in either repo |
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
- `benchGHM.py --startgate`: the first run of this round gave `deep-read` 3,803 bytes; four later runs gave 4,212. The budget was set from the stable 4,212 (5,100), not the outlier. CAUSE FOUND (2026-12-04): `fractal.py hook` (SessionStart) prints one line, "fractal: first build started...", while the repo has no card index, and starts the build in the background; once built it prints the root card plus help (about 1,335 bytes). `graph_fresh.py` likewise printed 92 bytes only on its first run ("The code graph was rebuilt"). Evidence: five hook runs on one throwaway deep-read repo gave fractal 834, 1335, 1335, 1335, 1335 and graph_fresh 92, 0, 0, 0, 0; totals 3,805 then 4,214. `run_hooks` keeps the fastest of three runs, so which of the first-run (short) or settled (long) output was counted depended on timing against the background build: a race, not a measuring fault in the preset. FIXED: `start_bytes` now repeats the SessionStart hooks (0.5 s apart, at most 10 times) until two runs in a row print the same size, so it reports the settled workspace; `startgate_selftest` has a hook that is brief on its first run only and asserts 100 bytes. Budgets set from the 4,212 figure stand.
- Nothing else was repaired here. No bug turned up in the code this round.

## Single point of failure
Recheck 2026-12-04 (command: `python3 loadout/kits/limit/budget/budget.meter/budget_meter.py --check <transcript>` over every `~/.claude/projects/**/*.jsonl` in this container, turns under 20 lines skipped by line count): 12 transcripts found, 3 skipped as tiny, 9 run. 8 of the 9 are subagent transcripts and hold 0 main-thread requests, so they price nothing. Only 2 transcripts gave requests: one long session with 267 requests, 266 pairs priced, 13 broke the 10% floor (4.9%), median ratio 0.90, worst 1.36; and one with 1 request, 0 pairs. Pooled rate is therefore the same 13/266 = 4.9% (one usable transcript, one model family). Verdict: the 13.9% was not reproduced (4.9% here), the two rates differ by almost 3x between sessions, and the sample is still effectively one transcript. The floor is still unproven either way: not enough independent transcripts here to settle it.

The meter floor. On the one transcript here, 13.9% of next requests break the 10% floor, and the median is 0.92. The number moves with the model mix and the size of tool results, and only one model family was measured. It is a lead, not a verdict.

## Next decider
Max's call on the price layer: is a floor of 10% over one transcript enough to let any piece act on `.claude/layers/price.json`? The answer decides whether the 13.9% breaks matter. Until then no piece reads it except `settings_merge.layer`'s selftest.
Second: a paid bare run per round for `ledger.control` (about $2 cap), to measure bare drift between days.

## Not verified
- Whether any stack that includes these pieces saves tokens against bare: no 5 v 5 round was run, and no paid run was spent (paid spend: $0.00).
- The meter floor on any transcript other than this session's.
- `cache.edit` on a workspace with a start-loaded file: none exists here.
- `presetGHM` apply on a Windows machine: the start budgets were measured on Linux only.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: start_bytes budgets for presets/use/: done, 12 of 12
  Later reading (fixed 2026-12-04, row 5 now true): Change to: 'start_bytes budgets: NOT written. presets/use/ has 10 json files and 0 carry start_bytes; benchGHM.startgate reads the key from the json, so the gate checks nothing yet. Measured figures (deep-read 4,212 etc.) are in the run log only.'
- Claim: presetGHM selftest OK (178 presets)
  Later reading: Append a dated note: '(178 presets on 2026-11-28, pre-port; 190 on 2026-11-30)'.
- Claim: trim/tools.unused receipt: ticket 19: 39 to 8 tools, -54%
  Later reading: Change to: 'trim/tools.unused receipt (ticket 19): 39 to 8 tools (-79%); the empty-folder start went from 39,782 to 18,472 tokens (-54%, one real haiku start).'
- Claim: cache.order: 22-cards.md: -0.04% with the exclude switch, 5 v 5
  Later reading: Change the receipt to: 'cache.order: COSTS (saves 0) per 22-cards.md line 38; the -0.04% exclude-switch figure is on the cache.static row (line 37).'
- Claim: bare drift kill test cannot run: no sheet+model has bare on 2 days with 3+ runs
  Later reading: Replace with: 'bare drift kill test: as of 2026-11-30, 3 sheet+model pairs qualify (recall-exam a26603da0168 haiku, wide-exam c8fc1f123a30 sonnet, headroom-exam d0d6ea331103 haiku). As of 2026-11-28 none did.'
- Claim: PIECES.md says 'not benched' for index.trigram, memory.clock, tools.unused
  Later reading: Either add 'not benched' to the three PIECES.md rows, or change the ticket to say their bench-status column is empty.

- Claim: card 24 `cache.edit` built.
  Later reading: REMOVED 2026-11-30. Master gained `cache.startfile` (card 013 of the second set), which warns on the same thing: an edit to a file loaded at start. Two pieces for one job break the repo's no-second-copy rule, and the dupes check caught it (`start_files` in both). The later piece is on master, so this one went.
