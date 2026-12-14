type: experiment
status: closed 2026-11-28 (written 2026-11-28 by cloud session 012R3Cnc on Max's ask, as ticket 24; numbered 26 on master. Its two arms keep the names `t24-ledger` and `t24-memory`, as in the usage rows; they live in `loadout/presets/experiments/t26/`)
blocked-by: 25 (its arms and results are not redone here)

# 26: when a session compacts again and again, which piece cuts what it pays again (REPAY)?

## Max's words (verbatim, 2026-11-28)

Asked "Want me to build a task that compacts 3+ times, so the ledger and indra can be measured properly?":
"yes absolutely."

## Why a new task

On ticket 25's long task 84 of 87 runs never compacted, so nothing that acts after a compaction could show a
saving. `long-task/repay-exam.toml` is the same task (4 changes, 9 late turns, 10 checks by code) made to compact.

Found while building it: **Claude Code clamps `CLAUDE_CODE_AUTO_COMPACT_WINDOW` to 100,000 at least** (its code:
a value below the minimum becomes `iF=1e5`). Windows of 45,000 and 30,000 still compacted once a run, at 67k.
The trigger moves with `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`: at 45 of a 100,000 window, lean-long compacts 5-6 times
a run and still passes all 10 checks. Sheet label `repay-exam.toml 5b4bd66fa907`.

## Arms (all on lean-long as merged 2026-11-27; 3 runs each, order rotated over three chains)

| arm | what changes |
|---|---|
| lean-long | - |
| lean-long~compact.indra | the compaction summary without indra's form |
| lean-long~compact.base | the compaction summary not told what to keep |
| t24-ledger | + recall.ledger (after each compaction, the files already read and edited, up to 40 lines) |
| t24-memory | + recall.ledger + packet.handbrief |

## Results (sonnet, 2026-11-28; every run RIGHT, 10/10 checks)

| arm | runs ($) | median | vs lean-long | compactions a run | verdict |
|---|---|---|---|---|---|
| lean-long~compact.base | 1.139 1.191 1.244 | 1.191 | -3% | 6 6 6 | TIE: compact.base shows no receipt |
| lean-long | 1.002 1.203 1.251 1.261 | 1.227 | 0 | 5 6 6 6 | - |
| t24-memory | 1.043 1.414 1.617 | 1.414 | +15% | 9 7 5 | TIE, leans costlier |
| lean-long~compact.indra | 1.295 1.461 1.608 | 1.461 | +19% | 7 8 6 | **compact.indra SAVES**: every run without it over every run with it |
| t24-ledger | 1.066 1.662 1.709 | 1.662 | +35% | 5 9 9 | TIE, leans costlier |

- REPAY itself: the same task that does not compact costs lean-long $0.715-0.872 (ticket 25, merged); compacting
  5-6 times costs $1.00-1.26, about 50% more. Compacting is the dearest thing a long session does.
- Why indra pays: its summary is short and keeps decisions with reasons; without it the session compacted more
  (6-8 against 5-6) and took more turns (78-91 against 67-86).
- Why the ledger costs: what it gives back after a compaction (up to 40 lines) fills the context again, so the
  next compaction comes sooner: two of its three runs compacted 9 times. A memory given back must be smaller
  than what it saves reading, or it feeds the compaction it means to heal.

## Verdict

- compact.indra moves from `judged` to `measured` in lean-long and lean-short (+19% without it, ranges apart).
- compact.base: no receipt here (a tie at -3% without it). It stays by judgment: with indra present they overlap;
  a candidate to merge into compact.indra if a second task shows the same.
- recall.ledger and packet.handbrief: not added. They stay stackables marked as costing on this task.
- Built 2026-11-30 on Max's "proceed": `recall.ledger --edits` gives back only the files edited since the last
  compaction, at most 10 (the ledger now marks each compaction). Arm `t26-edits` (lean-long as of 2026-12-02 plus it).

## The smaller ledger (2026-12-02, Max: "no start it now"; the week read 86%, so `--plan-stop 0.9` for this run)

3 runs each, sonnet, this sheet, lean-long as on master that day; every run 10/10 after a regrade (below).

| arm | runs ($) | median | compactions | turns | verdict |
|---|---|---|---|---|---|
| t26-edits | 1.182 1.296 1.440 | 1.296 | 6 7 7 | 80 78 41 | TIE (-7%, ranges overlap) |
| lean-long | 1.041 1.398 1.800 | 1.398 | 5 7 10 | 70 93 123 | - |

- The short ledger does not feed the next compaction as the full one did (+35%): a tie, and a narrower range
  ($0.26 wide against lean-long's $0.76). Not in any preset; it stays a stackable.
- Regrade: `late-where`'s key found four more `def where(` in workshop/archived/brain/ (now on branch `archive/workshop-archived`) (added to master
  2026-11-30), so it gave no single truth and every run read 9/10. Every session answered
  `loadout/presets/presetGHM.py`, the true file. The key now skips `archived/` in this sheet, `long-cloud-exam.toml`
  and both race sheets; the 60 rows carry `regraded`.

## Fold compact.base into compact.indra? (2026-12-03, same run as ticket 25's finals)

| arm | runs ($) | median | verdict |
|---|---|---|---|
| lean-long~compact.base | 1.228 1.241 1.509 | 1.241 | TIE (lean-long 1.172 1.246 1.687, median 1.246) |
| lean-long | 1.172 1.246 1.687 | 1.246 | - |

- A tie again (2026-11-28: -3%; now 0%). Removing compact.base saves nothing measurable, and it carries what
  the bench cannot price: Max's rulings word for word through a compaction. Not folded; it stays in every
  preset that has it.

## Spend

About $22 list (15 runs and 3 calibrations), Max's week from 21% to 24%. The smaller ledger: about $8.5 (6 runs), 2026-12-02.
