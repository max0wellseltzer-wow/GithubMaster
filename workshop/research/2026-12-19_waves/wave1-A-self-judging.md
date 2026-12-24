# Wave 1-A: what GHM's own self-judging tools say (2026-12-19)

All commands run from `/home/user/GithubMaster` on branch `claude/jolly-franklin-uz2o69`, cloud container.
Nothing was committed. No command here wrote a file in the repo (checked with `git status` before and after each).

Short version: **none of the four loops has produced a verdict yet.** The forecasts have never been scored (0 of 82
bets settled). The simplification test finds 0 SIMPLIFY and 0 KEEP among 14 one-piece-out arms; all 14 are MORE RUNS.
`retireGHM` names 1 idle piece of 438. Full use reads **43.9 %**, but that figure leaves out Deck, so it cannot be
compared directly with the 28.1 % baseline (see section 3).

---

## 1. Forecasts: who predicts best?

`python -B workshop/bench/forecastGHM.py score` prints 82 lines, and every one is `open`. No per-predictor summary is
printed because nothing has been graded.

`python -B workshop/bench/forecastGHM.py score --curve` prints `no settled bets: nothing to draw a curve from`.

| predictor | bets | settled | open |
|---|---|---|---|
| soupGHM | 37 | 0 | 37 |
| itemsGHM | 26 | 0 | 26 |
| nextGHM | 19 | 0 | 19 |
| **all** | **82** | **0** | **82** |

**Answer: there is no data on who predicts best, whether anyone is calibrated, or whether anyone is learning.**

Why nothing settled (read-only diagnosis, `/tmp/claude-0/s/947666330041/scratchpad/w/fc_diag.py`, using
`armsGHM.load` + `whole_sessions`, the same rows `score` reads):
- All 82 bets come from a single `bots` burst between 2026-12-14T08:17:52 and 08:18:35. Every predictor is a bot, so
  no person or session ever placed a bet.
- After those bets, 176 whole sessions ran (out of 2,811 total; the newest row is 2026-12-18T20:42:21). Almost none of
  them ran the arms and sheets that were bet on:

| runs since the bet / runs needed to settle | bets |
|---|---|
| 0 / 3 | 28 |
| 0 / 5 | 38 |
| 0 / 25 | 7 |
| 0 / 40 | 5 |
| 1 / 5 | 4 (bare, x-apex on resume-exam) |

The loop is open on the run side. The tournament plans that the bots bet on (`tournaments/open/`) were never
actually run. To close it, run those plans: about 3–5 runs each for the bare, frugal, lean-long and x-apex arms on
hard2, recall and resume would settle most of the 3- and 5-run bets.

## 2. Retirement: SIMPLIFY / KEEP / MORE RUNS

### 2a. Default report
`python -B workshop/bench/retireGHM.py --help` does not print help. There is no such flag, so it falls through to the
default report. That report reads 1,618 leave-one-out rows: 112 piece rows (3 of them COSTS) and 1,506 whole-preset
rows (12 COSTS). Two pieces have a COSTS row, and **`odds()` calls none of them COSTS**:
- `reads.fence`: 2 COSTS, 9 no receipt yet, 11 too few runs (of 22). Both COSTS rows are under `lean-deep`, and that
  preset's pieces have changed since (sha 7602e0f59e9c / 92e595f88c80, now d439959447de), so the rows are history.
- `reads.once`: 1 COSTS, 1 RECEIPT, 10 no receipt yet, 11 too few runs (of 23). The same stale-sha caveat applies.

The whole presets it calls COSTS are listed for information only, with no lines given: sure-quality (x4), plan (x2),
deep, t20-plug-claude-mem, x22b-budget-meter, x22b-scaffold-drill, lean-long, and ultra-cloud. ultra-cloud got 0/3
RIGHT with the preset against 14/22 without it on wide-four (sonnet), which is the only correctness gap in the list.

### 2b. Simplification, binomial SPRT over all arms
`python -B workshop/bench/retireGHM.py simplify --all` (margin 10 %, lines ±2.94). Note that `simplify --all` has no
`--gsprt` mode in the code (`retire_main` checks `simplify --all` first and ignores other flags), so GSPRT was run
arm by arm in 2c.

### 2c. Simplification, Fishtest GSPRT (trinomial) and pentanomial, per arm
`python -B workshop/bench/retireGHM.py simplify PRESET PIECE --gsprt` and `... --penta` for each of the 14 arms that
`--all` found (delta 0.15, tie 0.10, lines ±2.94 = ln 19).

| preset without piece | binomial LLR (rounds) | GSPRT LLR (rounds) | L/D/W | mean score without | penta LLR (rounds) | verdict (all three) |
|---|---|---|---|---|---|---|
| lean-deep ~ reads.outline | +2.42 (4) | +1.43 (4) | 0/1/3 | 0.88 | +0.36 (2) | MORE RUNS, closest to SIMPLIFY |
| lean-long ~ reads.once | +1.81 (5) | +1.05 (5) | 1/1/3 | 0.70 | +0.71 (4) | MORE RUNS, leaning SIMPLIFY |
| lean-deep ~ reads.once | +0.60 (3) | +0.45 (3) | 1/0/2 | 0.67 | +0.36 (2) | MORE RUNS |
| cx-ceiling ~ cache.handoff | +0.60 (1) | +0.36 (1) | 0/0/1 | 1.00 | +0.00 (0) | MORE RUNS |
| lean-long ~ graphify.base | +0.60 (1) | +0.36 (1) | 0/0/1 | 1.00 | +0.00 (0) | MORE RUNS |
| lean-long ~ trim.pointer | +0.60 (5) | +0.29 (5) | 2/1/2 | 0.50 | +0.71 (4) | MORE RUNS |
| lean-deep ~ reads.fence | +0.60 (3) | +0.21 (3) | 1/1/1 | 0.50 | +0.36 (2) | MORE RUNS |
| lean-long ~ compact.base | +0.60 (3) | +0.21 (3) | 1/1/1 | 0.50 | +0.36 (2) | MORE RUNS |
| lean-long ~ rtk.base | -0.60 (1) | -0.26 (1) | 1/0/0 | 0.00 | +0.00 (0) | MORE RUNS |
| race-short ~ cache.keep | -0.60 (1) | -0.26 (1) | 1/0/0 | 0.00 | +0.00 (0) | MORE RUNS |
| lean-long ~ compact.indra | -0.60 (3) | -0.79 (3) | 2/1/0 | 0.17 | -0.26 (2) | MORE RUNS, leaning KEEP |
| lean-long ~ packet.state | -1.21 (4) | -1.05 (4) | 3/1/0 | 0.12 | -0.52 (4) | MORE RUNS, leaning KEEP |
| lean-long ~ tools.lean | -0.60 (5) | -1.31 (5) | 3/2/0 | 0.20 | -0.52 (4) | MORE RUNS, leaning KEEP |
| x-defs-where ~ index.defs | -1.21 (10) | -1.61 (10) | 6/3/1 | 0.25 | -1.22 (10) | MORE RUNS, closest to KEEP |

**SIMPLIFY: none. KEEP: none. MORE RUNS: all 14.** No arm has more than 10 paired rounds, and 4 arms have only 1.
Under GSPRT, the two nearest to SIMPLIFY are `lean-deep ~ reads.outline` (+1.43 of the +2.94 needed) and
`lean-long ~ reads.once` (+1.05). The nearest to KEEP is `x-defs-where ~ index.defs` (-1.61 of -2.94).
`retireGHM`'s own `simplify_sim` design (Fishtest) needs tens of rounds per arm, not 1–10.

One observation: `reads.once` shows up in the default report's COSTS rows, and it also leans SIMPLIFY under both
lean-deep and lean-long. That makes it the most promising piece to give more runs to.

## 3. Full use

`python -B workshop/bench/fulluseGHM.py`:

| part | now | baseline (STATUS.md, Cycle 0) |
|---|---|---|
| stacked (in any stack) | 75.5 % (333/441) | 44 % |
| benched | 50.8 % (224/441) | 41 % |
| hooks whose event ran | 49.3 % (37/75), from 2 transcripts | 52 % |
| skills invoked | 0.0 % (0/49) | 0 % |
| Deck features | n/a (no `deck` in this container) | 3.5 % |
| **OVERALL** | **43.9 %** (mean of 4 parts) | **28.1 %** (mean of 5) |

These two numbers are not like for like. Deck is missing here and so drops out of the mean. If Deck is put back at
its baseline 3.5 %, the overall becomes (75.5+50.8+49.3+0+3.5)/5 = **35.8 %**. If the baseline is scored without Deck
instead, it is (44+41+52+0)/4 = 34.25 % against 43.9 % now. Either way the rise comes from **stacked (+31.5 points)**
and **benched (+9.8)**. Hooks are 2.7 points lower, measured from only 2 transcripts in this cloud session. Skills
are still at 0 of 49 invoked.

What failed: the first run crashed with `FileNotFoundError: .../workshop/maps/PIECES.md`. That file has not been
committed since 0012ec41 ("Generated piece map no longer committed"), and `fulluseGHM` reads it without generating
it first. A fresh clone therefore cannot run `fulluseGHM`. I did not run `benchGHM.py --map`, because it writes files.
Instead, a wrapper (`/tmp/claude-0/s/947666330041/scratchpad/w/fu_mem.py`) built the map in memory with
`benchGHM.write_map`, with writes intercepted, and fed it to `fulluseGHM.main`. Shortly afterwards a concurrent
session generated `PIECES.md` (git-ignored, mtime 04:00:28; my wrapper does not change it). The plain command then
ran, and its output matches the wrapper's exactly. **Fix worth making:** `fulluseGHM` should build the map itself
when it is missing, as lookGHM and soupGHM do.

## 4. Idle and unheard

`python -B workshop/bench/retireGHM.py idle` (exit 1): **IDLE 1 of 438 pieces**: `loadout/kits/limit/timebox/timebox.turns`.
Nothing uses it and nothing has measured it.

`python -B workshop/bench/retireGHM.py unheard` printed
`/home/user/GithubMaster: 0 of 0 installed pieces unheard in 0 transcripts, 30 days (no transcript: nothing can be said)`.
It produced no result in this cloud container. The only transcript folder is `~/.claude/projects/-home-user` (cwd
`/home/user`, not inside the repo), and this checkout's settings install no tracked pieces. To get a result, it has
to be run on Max's PC against real workspace transcripts.

## What these loops need to close
1. **Forecasts:** run the open tournament plans the bots bet on. Until then, the predictor league is empty.
2. **Simplify:** add rounds to the 14 one-piece-out arms. Start with `reads.once` and `reads.outline`, the closest to
   SIMPLIFY, and `index.defs`, the closest to KEEP.
3. **Full use:** make `fulluseGHM` generate PIECES.md when it is missing, and measure Deck where `deck` exists so the
   number can be compared with the 28.1 % baseline.
4. **Unheard:** run it on the PC.
