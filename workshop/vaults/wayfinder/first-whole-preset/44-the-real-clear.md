type: experiment (built and kept; the paid 5 v 5 not run)
status: measured 2026-12-05: paid 5 v 5 run, $7.32 list; clearing did not pay (tokens -2.1%, dollars +11.0%, no receipt either way); not yet read by a second reader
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
  benchGHM's. One arm a command. It refuses (exit 2) a sheet benchGHM would not clear: `fresh` other than "budget", no
  `build` or `then`, `clear_at` outside 1 to the number of `then` turns (9 here), a second question carrying `fresh`
  or `clear_at`; and `--keep`. After the run it exits 4 with `CLEAR DID NOT FIRE` if the forced caller never spoke
  (those rows hold no `fresh_hop` and are not counted). `clearGHM.py --selftest` prints `CLEAR OK`; it now also runs
  main() against a stub benchGHM.main. 13 mutations in a scratch copy outside the repo each printed `CLEAR FAILED`:
  the forced caller not installed; the `--keep` refusal removed; any `fresh` value accepted; `build` not required;
  no upper bound on `clear_at`; upper bound one too high; a second `fresh` question allowed; the did-it-fire check
  removed; `>=` at `at - 1`; the once-only flag removed; zero arms accepted as one; the first transcript checked
  instead of the last; `clear_at = true` allowed.

## Results

| measure | one session (lean-bone) | cleared at turn 5 (lean-bone) | command |
|---|---|---|---|
| paid runs this ticket | 5 (see "The paid 5 v 5" below) | 5 (see below) | first try, earlier the same day: the pilot printed `STOPPED: the plan's window is at seven_day 92% (2026-12-05T05:50:15 (probe)), at or over --plan-stop 70%; no arm started`, exit 3 |
| dollars a run | ticket 43: 0.69 0.71 0.71 0.73 0.76, mean 0.720 (quoted from 43) | measured below: mean 0.770 | - |
| right | ticket 43: 5 of 5 | measured below: 5 of 5 | - |
| R (what the fresh session re-read) | - | not measured: no fresh session ran | - |
| replay's prediction for one clear after turn 5, R = 0, compaction call added back | -18.6% -9.1% -8.2% -7.8% -6.9% (a clear COSTS that much) | | `predict2.py` below |
| same, R = 20k | -22.3% -21.6% -20.2% -19.7% -7.7% | | |
| same, R = 50k | -34.6% -33.2% -32.4% -22.3% -7.7% | | |
| first replay, compaction left out (wrong, kept for the record) | R = 0: -20.0% -19.2% -18.7% -18.2% -16.3% | | `predict.py` |

The prediction: `breakevenGHM.replay_cuts(turns, handoff=5000, reread=R, cut_at=k)` on each of ticket 43's five
lean-bone one-session runs (usage.txt rows of `long-cloud-exam.toml e421333d6a2b`, arm lean-bone; the ten per-turn
transcripts in /tmp/exam-transcripts joined in order), k = the last request of turn 5 (request 36 to 39 of 50 to 55).
The sessions start at 17.1k context, peak at 66.1k to 66.8k, and the context at the cut is 27.2k to 66.8k. Replay
dollars 0.629 to 0.696 a run against 0.688 to 0.757 on the rows (the replay prices 8% lower).

The window is set to 100,000 (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`), and every one of the five runs auto-compacts once,
at 66,922 to 67,423 tokens (compact_metadata `trigger auto`, `pre_tokens`), down to 5,220 to 6,295, in turn 7, 6, 7,
4 and 8. The whole 8% gap is that compaction request: row minus transcript price is 0.000 on every turn but the
compaction turn, where it is $0.061, $0.057, $0.069, $0.051 and $0.059. So the one-session side is already
auto-compact, and the pair is auto-compact against clear-plus-handoff. `predict2.py` adds that call back: the base is
the rows' bill, and the clear after turn 5 is taken to remove the compaction when it fell in turn 6 or later (4 runs
of 5; in the run that compacts at turn 4 it stays). That the cleared session never compacts later is assumed, not
measured. Both scripts live in this session's scratchpad (`predict.py`, `predict2.py`), not in the repo.

## The paid 5 v 5 (2026-12-05, 13:45 to 15:26 UTC)

The seven-day window was back at 10%, so the plan guard let the runs start. Sonnet, arm lean-bone, both sides.
One session = `long-cloud-exam.toml e421333d6a2b` with benchGHM. Cleared = `clear-cloud-exam.toml 03afe4b029d4`
with clearGHM. The pilot is cleared run 1. Pairs ran 2 side by side, one of each kind.

| run | one session: tokens, list $, auto-compactions | cleared: tokens, list $, hops, auto-compactions |
|---|---|---|
| 1 | 2,200,656, $0.633, 1 | 1,994,598, $0.711, 1 hop, 0 |
| 2 | 2,484,343, $0.768, 1 | 2,155,624, $0.675, 1 hop, 0 |
| 3 | 2,099,420, $0.667, 1 | 2,528,279, $1.001, 1 hop, 1 |
| 4 | 1,920,648, $0.675, 1 | 2,017,798, $0.787, 1 hop, 1 |
| 5 | 2,384,611, $0.726, 1 | 2,165,363, $0.675, 1 hop, 0 |
| mean | 2,217,936, $0.694 | 2,172,332, $0.770 |
| median | 2,200,656, $0.675 | 2,155,624, $0.711 |
| right | 5 of 5 | 5 of 5 |

- RESULT: the forced clear fired in all 5 cleared runs (clearGHM exit 0 each time; each run has exactly one row with
  `fresh_hop`). Before today it had never run end to end.
- RESULT: clearing did not pay. Mean tokens -2.1%, mean list dollars +11.0% (median +5.3%). No receipt for either
  side, on tokens or on dollars: the ranges overlap.
- RESULT: a clear does not always avoid the later auto-compaction. 2 of 5 cleared runs compacted anyway, and they are
  the two dearest ($1.001, $0.787). The replay assumed this never happens.
- RESULT: the 3 cleared runs that did not compact cost $0.711, $0.675, $0.675 (mean $0.687), against $0.694 for one
  session. That is a tie, not a win.
- RESULT: by token kind, a cleared run writes more cache (83,855 against 66,851 tokens a run, +25%) and more output
  (22,458 against 20,710, +8%), and reads a little less. The extra cache write at the 1h rate is about the size of
  the dollar gap.
- LEAD: the replay said 6.9% to 18.6% more dollars at R = 0. The measured mean (+11.0%) sits inside that range, but
  for a partly different reason (compaction not avoided in 2 runs), so do not count this as the replay being proven.
- Paid: 10 runs, $7.32 list (cleared $3.85, one session $3.47). Under the $12 cap.

Command for every number above: sum each run's rows in `workshop/bench/usage.txt` (rows of 2026-12-05T13:55 to
15:25 whose sheet is one of the two above; a run's rows share one time stamp, give or take a second).

## What is a result, what is a lead

- RESULT: the pair exists and is kept: the same task twice, once with a real clear and handoff at a fixed turn,
  both pinned to commit 13fd8793, both keepers at 0 faults, and a tool that makes the clear happen.
- RESULT: no paid run. The bench's own plan guard stopped the pilot; it was not overridden (`--plan-stop` left at its
  default), so the receipt rule, both bills, both right counts and R are all still open.
- LEAD (replay, 5 runs, no real clear): on this task a clear after turn 5 costs 7% to 19% more at R = 0 (four runs
  7% to 9%; the run that compacted before the cut 19%), and more as R grows. It agrees with ticket 36's exam rows (best
  cut -5% to -13%): auto-compaction at about 67k already does the shrinking a clear would do, so there is little rent
  left for a clear to save and the fresh start's write plus the handoff are not paid back.

## Weakest point

The task, not the tool. The long task's window is set to 100k and it auto-compacts at about 67k, once a run, so it
stays under 67k only because it compacts there, while ticket 31 found 92% of a real session's spend after 200k. A real 5 v 5 here would most likely confirm the replay (clearing loses) and say
nothing about the long sessions where a clear might pay. The over-50% gap is not likely to be found on this sheet.

## Next decider

When the seven-day window is under 70% (the bench probes it itself): the pilot, one cleared run with the command in
the table, then 5 + 5 interleaved, at most 2 side by side, $12 list cap (ticket 43's lean-bone runs cost $0.69 to
$0.76, so about $7.5 for ten). Read on the cleared rows: `fresh_hop`, the handoff note in session 1's last turn, and
R = the fresh session's context at the end of its first turn less its first request's context (breakevenGHM's
priced_turns on its transcript). The replay (with the compaction call) held if the cleared side costs about 7% to 19% more than the one-session side
(R = 0; more if R is large), and it did not hold if clearing is cheaper on every run. Read also whether any cleared run
auto-compacts after the clear (predict2 assumes none). If it held, the decider after it is a sheet with a 300k+ window
(no compaction before 200k), not more runs of this one.

## If clearing wins (not reached)

Not written: clearing did not run, so nothing here says a preset or piece should change. The pieces it would name are
budget.fresh (when), compact.seal (the note) and packet.handbrief (the brief the fresh session reads).

## Not verified

- These paid numbers have not been attacked by a second reader yet.
- Whether the two cleared runs that compacted would repeat; 5 runs a side is small.
- R (the rent/buy point) from paid data.
- That clearGHM's forced hop works end to end in a real session (the selftest uses a fake fresh_says caller and a stub
  benchGHM.main; benchGHM's own hop selftest covers the hop itself).
- That a cleared session avoids the compaction it would have had (predict2's assumption), and the price of the
  compaction request itself beyond the row-minus-transcript gap.
- The replay prediction against reality; it is ticket 36's model, unchanged.
- That the joined per-turn transcripts are the whole session (requests counted 50 to 55, none unpriced).

## Second reader

1. "The one-session runs auto-compact at about 67k, not 100k; the replay leaves out that call" (wrong number). Reproduced:
   compact_metadata `auto`, pre_tokens 67423 in 20261204-072524-long-cloud.jsonl; row minus transcript price is 0.000
   on every turn but one per run ($0.051 to $0.069). Fixed in the ticket: window 100k, auto-compacts at ~67k once a
   run; the replay restated with the compaction call added back (`predict2.py`): -6.9% to -18.6% at R = 0, was -16.3%
   to -20.0%; the "held if" line now uses the new range; the three wrong sentences rewritten.
2. "A cleared run can silently run as one session" (weak test). Reproduced: clear_plan returned (5, '') for
   fresh = "yes" and (99, '') for clear_at 99. Fixed in `workshop/bench/clearGHM.py`: clear_plan requires
   fresh = "budget", build, `then`, 1 <= clear_at <= len(then), and no other question with `fresh` or `clear_at`;
   main() exits 4 with `CLEAR DID NOT FIRE` when the forced caller never spoke; a new main_selftest drives main()
   with a stub benchGHM.main (handed the forced caller, `--keep` refused, exit 4 when silent). Both of the reader's
   surviving mutations (patch removed, `--keep` refusal removed) now print `CLEAR FAILED`, with 11 more. Rows are not
   rewritten when the clear does not fire; the exit code and stderr line say so.
