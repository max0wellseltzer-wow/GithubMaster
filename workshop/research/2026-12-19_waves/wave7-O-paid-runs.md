# Wave 7-O: paid headless runs to close the self-judging loops (2026-12-19)

Follows `wave1-A-self-judging.md` (82 bets open, 14 one-piece-out arms all MORE RUNS). Max authorized paid headless
`claude` runs for this session with no spending cap. Branch `claude/jolly-franklin-uz2o69`, cloud container, `claude` 2.1.353.

Short version: **$1.71 logged over 93 exam runs (425 whole sessions), all on haiku. 18 of 82 bets are settled now,
up from 0. soupGHM predicts best. The simplify tests reached two verdicts: SIMPLIFY `lean-deep ~ reads.outline` and
KEEP `x-defs-where ~ index.defs`. The other 12 arms are still MORE RUNS.** No piece was removed. That is Max's call.

## How the runs were made
- **Proof first.** `claude -p "Reply with the single word: ok" --model haiku` worked ($0.0056, auth through
  `ANTHROPIC_BASE_URL`). One real exam run followed: `benchGHM.py --exam . --questions hard2-exam.toml --model haiku
  --arm x-apex`. It came back RIGHT for $0.04, and its rows landed in `usage.txt` (`usage.d/`) and `exams.txt`
  (`exams.d/`). That one run took about 16 minutes. About 12 of those were the arm's preflight, which runs the commit
  gate on a copy of GithubMaster. Every later run used `--no-preflight`, so a recall run took 35–110 s and a hard2
  run took about 3.5 min.
- **Driver.** `seriesGHM.py` runs one plan's series in order, so I used a small driver instead
  (`/tmp/claude-0/s/947666330041/scratchpad/o/runner.py`, not committed). It calls the same
  `benchGHM.py --exam . --questions SHEET --model M --arm ARM` that seriesGHM calls, and counts runs with
  `seriesGHM.count` from the time of each bet. Everything ran in one serial chain, one exam at a time.
- **Cost estimate before the batch.** I priced every open bet from the bench's own rows: the mean `cost_list_usd` per
  whole session for each sheet, model and arm, or the sheet's mean where an arm had no rows. Settling all 82 bets came
  to about **$54**, most of it sonnet (long-cloud about $28, resume about $22). The haiku chain I actually ran was
  estimated at about $7 and cost $1.71.
- **What was left out, and why.** Wall clock was the limit, not money. The cloud row history put a session at about
  16 min on resume (sonnet) and about 9 min on long-cloud (sonnet). The hard-cloud haiku run I started was only on
  change 4 of 9 after 15 min, so a run there takes about 35 min. Running serially, those three sheets would have
  taken 8+ hours, so they got no runs. I stopped the one hard-cloud run myself after 15 min. It wrote no row, and its
  tokens (estimated under $0.20) are not in the logged total. A first attempt to launch 9 runners in parallel was
  refused by the session's permission check, which applied the "one heavy job at a time" rule. Nothing ran from it.

## Spend (from usage rows written by these runs)
| sheet | model | arm | whole sessions | RIGHT | $ |
|---|---|---|---|---|---|
| hard2 | haiku | bare | 5 | 5 | 0.288 |
| hard2 | haiku | x-apex | 5 | 5 | 0.169 |
| recall | haiku | bare | 40 | 40 | 0.149 |
| recall | haiku | deep-read | 25 | 25 | 0.075 |
| recall | haiku | frugal | 40 | 39 | 0.111 |
| recall | haiku | frugal-twin | 40 | 40 | 0.112 |
| recall | haiku | lean-deep | 25 | 25 | 0.071 |
| recall | haiku | lean-deep~reads.outline | 25 | 25 | 0.069 |
| recall | haiku | lean-long | 30 | 29 | 0.066 |
| recall | haiku | solo-recall | 25 | 24 | 0.078 |
| recall | haiku | x-apex | 25 | 25 | 0.039 |
| recall | haiku | x-defs-where | 70 | 70 | 0.222 |
| recall | haiku | x-defs-where~index.defs | 70 | 70 | 0.255 |
| **total** | | | **425** | | **1.705** |

The real total adds the $0.0056 auth probe and the stopped hard-cloud run's unlogged tokens (estimated under $0.20).

## Forecasts: `forecastGHM.py score` and `score --curve`
18 bets are settled and 64 are still open (82 in all).

| predictor | settled | Brier | log loss | cost guess v real | said (P≥0.5) / got | skill v no-change | curve verdict |
|---|---|---|---|---|---|---|---|
| **soupGHM** | 9 | **0.008** | **0.052** | x1.38 too high | 0.99 / 0.99 | **+0.95** (Brier 0.008 v 0.167) | NOT YET |
| itemsGHM | 6 | 0.015 | 0.110 | x1.38 too high | 0.91 / 0.99 | +0.88 (0.015 v 0.125) | NOT YET |
| nextGHM | 3 | 0.095 | 0.366 | x1.13 too high | 0.69 / 1.00 | +0.00 (0.095 v 0.000) | NOT YET |

- **Best predictor: soupGHM.** It has the lowest Brier and log loss and the most bets settled, and it is the best
  calibrated: it said 0.99 and got 0.99. itemsGHM comes second and is slightly under-confident (said 0.91, got 0.99).
  nextGHM is under-confident (said 0.67–0.75, got 1.00) and shows no skill over the no-change baseline, which already
  scored 0.000 on its three bets.
- **Calibration and learning.** All three curves say `NOT YET`, because `--curve` wants 10 settled bets per tool.
  Every settled bet is on an easy sheet: recall is 99.6 % RIGHT and hard2 is 100 % RIGHT across these runs. So the
  ranking shows who calls "easy" well. It does not show who ranks arms on hard sheets.
- **Cost.** All three predictors guessed costs too high by about 1.1–1.4×, which suggests haiku runs now cost less
  than the old rows they priced from. x-apex on recall was overpriced 1.77×.
- Settled bets by series: recall/haiku bare (3), solo-recall (2), x-apex (2), lean-long (2), deep-read (1),
  frugal (1), frugal-twin (1); hard2/haiku bare (3), x-apex (3).
- Still open (64): hard-cloud/haiku (24 bets, 8 arms × 3 runs at about 35 min a run), long-cloud/sonnet (15 bets),
  resume/sonnet (17 bets), and hard2/haiku frugal, lean-long, cx-plain, deep-read, solo-recall (8 bets, about 3.5 min a
  run, so the cheapest next step).

## Simplify: `retireGHM.py simplify --all`, then `--gsprt` and `--penta` per arm
New rounds ran on recall-exam/haiku with the repo copy at `/home/user/GithubMaster` (working tree as of 04:46–06:30Z,
while other agents were editing). Rounds pair only the newest `pieces_sha` that both sides ran, so the new runs start
a fresh version. Older rounds of a superseded sha no longer count.

| arm (preset ~ piece) | rounds | binomial | GSPRT (L/D/W) | penta | verdict |
|---|---|---|---|---|---|
| **lean-deep ~ reads.outline** | 25 new | SIMPLIFY +3.41 (12 used) | **SIMPLIFY +3.07** (3/8/6, mean 0.59) | **SIMPLIFY +3.15** | **SIMPLIFY** |
| **x-defs-where ~ index.defs** | 70 (60 new) | MORE RUNS +0.00 (70) | **KEEP -3.10** (18/12/6, mean 0.33) | **KEEP -3.29** | **KEEP** (GSPRT and penta agree; binomial does not cross) |
| lean-long ~ reads.once | 5 (old) | +1.71 | +1.05 | +0.71 | MORE RUNS. **Moot**: `reads.once` is no longer in lean-long (`--arm lean-long~reads.once` → `REFUSED: no preset named`) |
| lean-deep ~ reads.once | 3 | +0.57 | +0.45 | +0.36 | MORE RUNS |
| lean-deep ~ reads.fence | 3 | +0.57 | +0.21 | +0.36 | MORE RUNS |
| cx-ceiling ~ cache.handoff | 1 | +0.57 | +0.36 | 0 | MORE RUNS |
| lean-long ~ graphify.base | 1 | +0.57 | +0.36 | 0 | MORE RUNS |
| lean-long ~ trim.pointer | 5 | +0.57 | +0.29 | +0.71 | MORE RUNS |
| lean-long ~ compact.base | 3 | +0.57 | +0.21 | +0.36 | MORE RUNS |
| lean-long ~ rtk.base | 1 | -0.57 | -0.26 | 0 | MORE RUNS |
| race-short ~ cache.keep | 1 | -0.57 | -0.26 | 0 | MORE RUNS |
| lean-long ~ compact.indra | 3 | -0.57 | -0.79 | -0.26 | MORE RUNS, leaning KEEP |
| lean-long ~ packet.state | 4 | -1.14 | -1.05 | -0.52 | MORE RUNS, leaning KEEP |
| lean-long ~ tools.lean | 5 | -0.57 | -1.31 | -0.52 | MORE RUNS, leaning KEEP |

**SIMPLIFY (Max's call; nothing removed):** `reads.outline` in `lean-deep`. Without it, lean-deep was no worse on
recall/haiku: 25/25 RIGHT for $0.069, against 25/25 for $0.071 with it. This is a recall-exam result. The older
4-round lean on wide-exam/opus agreed, but those rounds belong to a superseded sha and no longer count.

**KEEP:** `index.defs` in `x-defs-where`. Both sides were 70/70 RIGHT, but without index.defs every round cost more
($0.255 against $0.222, about 15 %), and GSPRT and the pentanomial test both cross the KEEP line. The binomial SPRT
reads +0.00 over 70 rounds. It ignores draws and has no cost-loss term, so it says nothing on an exam where both sides
are always RIGHT.

**MORE RUNS:** the other 12 arms got no new rounds. Their best existing rounds are on sheets this container can't sit
cheaply (long-exam on `C:/Autotrade.3`, repay, compact, wide). `reads.once` under lean-long can't be tested anymore.

## Other things found
- `tournaments/open/2026-12-14_blind-twins.txt` now reads **DONE** (frugal, frugal-twin and bare at 8/8 runs), but
  its grade line says `NO VERDICT YET: under 8 counted runs`. The run count (exams.txt) and the grader's count
  (usage rows) disagree on recall. The verdict block in PROOF.md and the `git mv` to `done/` are left for Max or a
  later session. I did not write either.
- Status blocks were refreshed by `seriesGHM --tournament FILE --status` in blind-twins, newcomer-stopwatch,
  outside-invaders, simulated-max and specialists.
- `--no-preflight` is what makes cloud runs affordable on time: preflight was about 12 of the 16 minutes in the one
  run that used it.

## Files
Data committed: 93 `workshop/bench/exams.d/` files and 475 `workshop/bench/usage.d/` files written
by these runs, the five tournament status blocks, and this note. `forecasts.txt` was not changed: `score` only reads
it, and no new bets were placed.
