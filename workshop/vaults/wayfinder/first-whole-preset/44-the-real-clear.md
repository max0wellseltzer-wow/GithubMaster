type: experiment (built and kept; the paid 5 v 5 not run)
status: open 2026-12-05: the bench's plan guard refused the pilot (seven-day window at 92%, stop at 70%); $0 spent
branch: g-clear (worktree /home/user/GithubMaster/.claude/worktrees/g-clear)

# 44: the real clear

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

Ticket 43: the best presets (lean-bone, lean-skeleton) cut 30% on the long task; the goal is over 50%. Ticket 36
(when-to-clear, `breakevenGHM.py`) says the rest is in session length, but every saving there is a replay. Its next
decider: the long task in one session against the same task cleared partway with a handoff. This ticket builds that
pair, keeps it, prices what the replay predicts for it, and was stopped by the plan guard before the first paid run.

## The sheet pair

| side | sheet | label | how it runs |
|---|---|---|---|
| one session | `long-task/long-cloud-exam.toml` (unchanged) | `long-cloud-exam.toml e421333d6a2b` | `python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/long-task/long-cloud-exam.toml --model sonnet --arm lean-bone` |
| cleared | `long-task/clear-cloud-exam.toml` (new) | `clear-cloud-exam.toml 03afe4b029d4` | `python -B workshop/bench/clearGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/long-task/clear-cloud-exam.toml --model sonnet --arm lean-bone` |

- `resume-exam.toml` is not this pair: it is a different task (momentum in autotrade3, a PC repo), and `resume` in
  benchGHM runs session 2 only after every `then` turn, so it cannot clear the long task partway.
- The new sheet is long-cloud's text word for word (same 10 asks, keys, hidden tests, references, `hide`,
  100,000 window), with a header, the question id `clear-cloud`, `fresh = "budget"` and `clear_at = 5`.
  Session 1: the four changes, more-stacks, late-presets, more-programs, late-defs. Then cache.handoff's note,
  finished by session 1. Session 2, told only where the note is: late-where, more-hooks, late-web, late-checks,
  late-stacks.
- Its copy is pinned like its twin: `clear-cloud-exam.toml = 13fd8793...` added to `long-task/base.txt`.
- Keeper, both sheets, before any paid run: `KEEP OK (clear-cloud-exam.toml: 0 faults)` and
  `KEEP OK (long-cloud-exam.toml: 0 faults)` (`benchGHM.py --exam . --questions <sheet> --keep`).
- `workshop/bench/clearGHM.py` (new): benchGHM's own hop (`fresh = "budget"`) only happens when budget.fresh's verdict
  speaks, and on this task it never does (ticket 22-race). clearGHM runs benchGHM's main() with `fresh_says` replaced
  by one that speaks once, when the session has had `clear_at` turns, and never otherwise. Handoff, rows and grade are
  benchGHM's. One arm a command; refused otherwise. `clearGHM.py --selftest` prints `CLEAR OK`; 7 mutations in a
  scratch copy outside the repo each printed `CLEAR FAILED`: `==`/`>=` turned to `>`; the once-only flag removed;
  budget.fresh's own answer passed through; the missing-transcript check removed; two marked questions allowed;
  `clear_at = 0` allowed; two arms allowed.

## Results

| measure | one session (lean-bone) | cleared at turn 5 (lean-bone) | command |
|---|---|---|---|
| paid runs this ticket | 0 | 0 | the pilot printed `STOPPED: the plan's window is at seven_day 92% (2026-12-05T05:50:15 (probe)), at or over --plan-stop 70%; no arm started`, exit 3 |
| dollars a run | ticket 43: 0.69 0.71 0.71 0.73 0.76, mean 0.720 (quoted from 43) | not measured | - |
| right | ticket 43: 5 of 5 | not measured | - |
| R (what the fresh session re-read) | - | not measured: no fresh session ran | - |
| replay's prediction for one clear after turn 5, R = 0 | -20.0% -19.2% -18.7% -18.2% -16.3% (a clear COSTS that much) | | `predict.py` below |
| same, R = 20k | -32.9% -32.3% -30.7% -24.0% -17.1% | | |
| same, R = 50k | -47.1% -46.4% -44.8% -24.0% -17.1% | | |

The prediction: `breakevenGHM.replay_cuts(turns, handoff=5000, reread=R, cut_at=k)` on each of ticket 43's five
lean-bone one-session runs (usage.txt rows of `long-cloud-exam.toml e421333d6a2b`, arm lean-bone; the ten per-turn
transcripts in /tmp/exam-transcripts joined in order), k = the last request of turn 5 (request 36 to 39 of 50 to 55).
The sessions start at 17.1k context, peak at 66.1k to 66.8k, and the context at the cut is 27.2k to 66.8k. Replay
dollars 0.629 to 0.696 a run against 0.688 to 0.757 on the rows (the replay prices 8% lower). The script lives in this
session's scratchpad (`predict.py`), not in the repo.

## What is a result, what is a lead

- RESULT: the pair exists and is kept: the same task twice, once with a real clear and handoff at a fixed turn,
  both pinned to commit 13fd8793, both keepers at 0 faults, and a tool that makes the clear happen.
- RESULT: no paid run. The bench's own plan guard stopped the pilot; it was not overridden (`--plan-stop` left at its
  default), so the receipt rule, both bills, both right counts and R are all still open.
- LEAD (replay, 5 runs, no real clear): on this task a clear after turn 5 costs 16% to 20% more at R = 0 and more as R
  grows. It agrees with ticket 36's exam rows (best cut -5% to -13%): with a 100,000 window the context never passes
  67k, so there is little rent for a clear to save and the fresh start's write plus the handoff are not paid back.

## Weakest point

The task, not the tool. The long task compacts at 100k and stays under 67k context, while ticket 31 found 92% of a
real session's spend after 200k. A real 5 v 5 here would most likely confirm the replay (clearing loses) and say
nothing about the long sessions where a clear might pay. The over-50% gap is not likely to be found on this sheet.

## Next decider

When the seven-day window is under 70% (the bench probes it itself): the pilot, one cleared run with the command in
the table, then 5 + 5 interleaved, at most 2 side by side, $12 list cap (ticket 43's lean-bone runs cost $0.69 to
$0.76, so about $7.5 for ten). Read on the cleared rows: `fresh_hop`, the handoff note in session 1's last turn, and
R = the fresh session's context at the end of its first turn less its first request's context (breakevenGHM's
priced_turns on its transcript). The replay held if the cleared side costs 16% or more over the one-session side.
If it held, the decider after it is a sheet with a 300k+ window (no compaction before 200k), not more runs of this one.

## If clearing wins (not reached)

Not written: clearing did not run, so nothing here says a preset or piece should change. The pieces it would name are
budget.fresh (when), compact.seal (the note) and packet.handbrief (the brief the fresh session reads).

## Not verified

- Any paid run: the pilot, the 5 v 5, both bills, both right counts, the receipt rule, R.
- That clearGHM's forced hop works end to end in a real session (the selftest uses a fake fresh_says caller; benchGHM's
  own hop selftest covers the hop itself).
- The replay prediction against reality; it is ticket 36's model, unchanged.
- That the joined per-turn transcripts are the whole session (requests counted 50 to 55, none unpriced).
