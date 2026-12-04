type: result
status: closed 2026-12-04 (written by cloud session 012R3Cnc; took 36 with tickets.py next and pushed it to its branch at once;
another session took 36 on master meanwhile (36-one-open-session). The name stays: names under workshop/ are frozen
(config/renames.txt, Max's to change), so 36 holds two topics, as 22-26 do. A number is claimed only on master)
blocked-by: 25, 26 (their runs are the data here; nothing is rerun)

# 36: eight tasks: the bench's noise floor, keys that break, a guard for the week, and what sessions pay for

## Max's words (verbatim, 2026-12-04)

"Do your 8 favorite tasks from here Fascinate your self completely well doing so"

Every task here is free: no session was started, no tokens spent. Max's week read 27% at the start, 32% at the end
(other sessions' work).

## 1. The bench's noise floor: how many runs a verdict needs

New: `benchGHM.py --power` (selftest `bench --power`). It pools every valid run of every setup with 3 or more runs on
one sheet and question, and measures how much one run's cost varies (pooled standard deviation of log cost).

- Long task only (44 setups): about 13%. All sonnet sheets (96 setups, 406 runs): about 18%.
- The rule tickets 17-26 used, "every run of one side under every run of the other", gets STRICTER with more runs,
  not sharper. Simulated with this bench's noise:

| real saving | 3 a side | 4 | 5 | 6 | 8 |
|---|---|---|---|---|---|
| 10% | 20% | 10% | 5% | 2% | 0% |
| 20% | 52% | 37% | 26% | 18% | 9% |
| 30% | 83% | 75% | 67% | 59% | 45% |

  (chance the rule calls a real saving; with no saving it calls one 5% of the time at 3 a side)
- A rank test grows sharper with runs instead. Runs a side for an 80% chance to see a saving (`--power`, all
  sonnet sheets): 5%: 170, 10%: 42, 15%: 18, 20%: 10, 30%: 5.
- So: a TIE on 3 runs a side (tickets 25 and 26: the four leads, the smaller ledger, lean-short's -12%,
  compact.base) means "not shown", not "no effect". Savings under about 15% cannot be seen on this bench at the
  number of runs it can afford. `--odds` (master's permutation test) is the right verdict; `--power` says how many
  runs it needs.

## 2. Answer keys that break when master grows

New: `benchGHM.py --keys SHEET...` and `keys_check()` (selftest `bench --keys`). Every question graded by its key's
answer must give exactly one truth on the copy a session would leave: the sheet's pinned base (base.txt), with its
reference patches applied. A path question whose key finds two paths is a fault too.

- Run on all 30 sheets on their pinned bases: 0 faults (102 s). The pins master added on 2026-12-02 (base.txt, Max's
  ruling) already stop the drift that broke late-presets and late-where.
- Run on HEAD instead (as a sheet with no pin would be read), it found what the pins hide: `where-replay` now has four
  files defining `replay(` (merge_conductor, test_lab, trialGHM, benchGHM); `where-forms` and `late-where` find copies in
  workshop/archived/; four preset questions name preset files that were archived since. Eight sheets have no pin yet
  (hard2, compact-exam-hard, long-exam, long-exam-5m, resume, the three reader sheets): their keys are read on HEAD.
- `sheetsGHM.py` now writes preset questions that find the preset by file name at grading time
  (`rglob` under loadout/presets), so a preset moved to archive/ does not break a future sheet. Frozen sheets are left
  as they are: their text is their label.

## 3. The bench refuses a broken key before it spends

`--exam` with arms now runs `keys_check` first (about 3 to 10 s a sheet) and refuses, exit 2, with the faulty keys
named. `--no-preflight` runs it anyway. Proved on a throwaway sheet with a failing key: refused, no session started.

## 4. budget.plan: every session hears how much of the week is spent

New piece `loadout/kits/limit/budget/budget.plan` (plan_guard.py on hookkit). SessionStart and UserPromptSubmit; it
reads the newest of the status line's log (`~/.claude/mods-data/limit_log.jsonl`, Max's PC), the bench's probe readings
(`~/.claude/plan-readings.jsonl`, written now by `plan_probe`) and the repo's bench rows, and adds one line per level a
session was not yet told: 70% keep turns small; 85% no bench, batches or fan-out without Max's yes; 95% finish, commit,
stop. Silent under 70%, never blocks, readings older than 12 h ignored. In lean-long, lean-short, sure-quality and
lean-talk (judged), and applied to GithubMaster's own stack (`config/stack.txt`: `with kits/limit/budget/budget.plan`).

## 5. Ticket numbers

New: `workshop/vaults/wayfinder/tickets.py` (`next`, `--check`, `--selftest`). Numbers 21-26 each hold two to ten
topics from sessions working at once; 25 and 26 collided again on 2026-11-30 while this session renumbered its
tickets to them (25-the-frontier and 26-the-long-task were made the same day). `next` gave 36 for this ticket, pushed at once to this
session's branch; another session still took 36 on master meanwhile (36-one-open-session), since a branch claims
nothing others read. Kept as 36 (frozen names); tickets.py's KNOWN now lists 36. `--check` fails on a new collision; the old ones are frozen in KNOWN. Not in the gate:
config/checks.txt is Max's to change. To add it: `python -B workshop/vaults/wayfinder/tickets.py --check`.

## 6. What this session paid for (its own transcript, 744 calls over 238 hours)

| billed as | share of the bill (input-price units) |
|---|---|
| cache reads | 60% |
| cache writes (1 hour) | 34%, of which 29% of the whole bill is 19 calls after a gap over an hour |
| output | 6% |

- The context per call: median 353,000 tokens, 90th percentile 538,000, at most 625,000. It compacted once in ten
  days and grew from 83k (day 1) to 625k (day 10).
- Why: this session started in /home/user, outside GithubMaster, so it ran with NONE of GithubMaster's settings or
  hooks (no lean-long, no compact.window, no budget.plan); the cloud environment sets
  CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=92 on a 1M window, so it compacts near 920,000 tokens: in practice never.
- Every wake after an hour (a GitHub event, Max's reply, a finished bench chain) rewrote about 500,000 tokens at
  twice the input price. Each such wake cost about as much as 25 ordinary calls (about 1M input-price units against about 35k).
- A simulation that caps the context (compacting at 400k / 200k / 100k) gives -64% / -77% / -84%. Upper bounds: it
  leaves out REPAY, the re-reading after each compaction that made ticket 26's task 50% dearer. The direction is
  not in doubt; the size is.

## 7. What lean-long puts in front of a session

`--startgate`: lean-long 1,139 bytes (all hook output), lean-short 1,515, sure-quality 2,015; no root CLAUDE.md;
20 repo skills listed under skillListingBudgetFraction 0.001. Against a start of about 15,500 tokens (ticket 20) the
preset's own bytes are about 2%. GithubMaster's side of the start is at the floor; the rest is Claude Code's own
system prompt and tool list, already cut by tools.core.

## Verdict: where the TOLL is now

1. Long-lived, supervised cloud sessions are the dearest thing Max runs, and they run with no GithubMaster settings
   at all when started outside the repo. Their context grows unchecked (compaction at 92% of 1M).
2. Next lever, not applied here (it changes Max's cloud environment, so it is his call): give cloud sessions a
   compaction window (CLAUDE_CODE_AUTO_COMPACT_WINDOW about 200,000-333,000, as lean-long's compact.window) and
   GithubMaster's user-level hooks (budget.plan) through the environment's setup script, then measure on a real
   multi-day session against this one.
3. Savings under 15% are below what the bench can see; stop chasing them with 3-run screens.
