# Favourites (Max's favourites=33, 2026-12-16)

Ranked by what the bench rows say, not by argument. Three instruments, all free (no session run):
1. **Quality against bare**: each arm's RIGHT rate minus bare's, on the same sheet and model, phase-1 rows of
   `workshop/bench/usage.txt` (10,885 rows), weighted by runs and shrunk toward 0 by `w/(w+10)` so thin evidence
   cannot top the list on luck. An arm below 0 is no favourite (Max: never trade quality).
2. **Cost against bare**: the same cells' list cost a run, as a ratio (x0.50 = half bare's cost). Cross-checked with
   `benchGHM.py --odds` (every arm below is SAVES there, chance it is nothing <= 0.03).
3. **Paired proofs** in `workshop/bench/PROOF.md` for the pieces at the end.

Score = quality (shrunk) + 0.1 x (1 - cost ratio). Runs and sheets are the evidence: an arm on 1 sheet with 7 runs is
a lead to buy more runs for, not a winner.

| # | arm | score | quality | cost | runs | sheets |
|---|---|---|---|---|---|---|
| 1 | race-short | +0.171 | +0.124 | x0.53 | 7 | 1 |
| 2 | race-early | +0.169 | +0.124 | x0.55 | 7 | 1 |
| 3 | race-all | +0.165 | +0.124 | x0.59 | 7 | 1 |
| 4 | lean-short | +0.119 | +0.085 | x0.66 | 16 | 3 |
| 5 | spark-long | +0.118 | +0.090 | x0.72 | 31 | 3 |
| 6 | lean-skeleton | +0.111 | +0.083 | x0.72 | 7 | 2 |
| 7 | heir-all-trimmed | +0.098 | +0.047 | x0.49 | 7 | 2 |
| 8 | heir-start-small | +0.092 | +0.047 | x0.55 | 7 | 2 |
| 9 | lean-bone | +0.084 | +0.042 | x0.58 | 52 | 5 |
| 10 | lever-effort-low | +0.083 | +0.020 | x0.37 | 20 | 1 |
| 11 | z-fuse | +0.080 | +0.041 | x0.61 | 42 | 5 |
| 12 | cross-short-wide | +0.079 | +0.029 | x0.50 | 7 | 2 |
| 13 | syn-focus-brief | +0.075 | +0.020 | x0.45 | 7 | 1 |
| 14 | syn-indra-receipts | +0.065 | +0.020 | x0.55 | 7 | 1 |
| 15 | lean-deep~reads.fence | +0.059 | +0.039 | x0.80 | 9 | 2 |
| 16 | heir-all-short | +0.058 | +0.005 | x0.47 | 9 | 2 |
| 17 | lean-deep~reads.once | +0.056 | +0.039 | x0.83 | 9 | 2 |
| 18 | x-defs-where | +0.056 | +0.015 | x0.59 | 10 | 1 |
| 19 | soup-champion | +0.056 | +0.037 | x0.81 | 8 | 1 |
| 20 | syn-delta-brief | +0.055 | +0.020 | x0.65 | 7 | 1 |
| 21 | lean-deep | +0.053 | +0.016 | x0.63 | 40 | 3 |
| 22 | x-defs-where~index.defs | +0.036 | +0.015 | x0.79 | 10 | 1 |
| 23 | sure-quality | +0.023 | +0.022 | x0.99 | 19 | 4 |
| 24 | solo-recall | +0.020 | +0.009 | x0.89 | 7 | 2 |
| 25 | soup-winner-2 | +0.017 | +0.000 | x0.83 | 6 | 1 |
| 26 | x-apex | quality tie | -0.009 | x0.51 | 120 | 6 |
| 27 | lean-long | quality tie | -0.002 | x0.66 | 209 | 11 |

Pieces (paired or exact proofs, not arms):

| # | piece | why |
|---|---|---|
| 28 | index.defs | x-defs-where x0.59 with it, x0.79 without, quality equal (`--odds`: SAVES 31%, 10/10 right both ways) |
| 29 | fractal start card trim | `--paired lean-deep lean-deep@GHM_START=full` recall-exam haiku: TIE, 15/15 against 14/15, -120 B start |
| 30 | bench `exam_told` | exam copies start with the doctor's one "known faults" line, not 17-26 "PIECES NOT WORKING" lines a session answered after its reply (2026-12-16) |

Not favourites, by the same rows: frugal (quality -0.227), x-apex-live (-0.143), lead-helpers (-0.075), s22-all
(-0.040), ultra-cloud (`--odds` COSTS).

What the list says about itself:
- The top 3 (race-*) and most of 6-20 stand on 7-10 runs and one or two sheets: the next runs to buy, not settled.
  The arms with breadth (5+ sheets: lean-bone, z-fuse, x-apex, lean-long) sit lower because breadth pulls a lift
  toward its true size. The memory note "Open disagreements between bench tools (no best preset yet)" still holds.
- `lean-deep~reads.fence` and `~reads.once` score above lean-deep against bare, but the controlled instrument says
  no: `benchGHM.py --rent` (each leave-one-out arm against lean-deep, same question and phase) gives right 44/44 with
  reads.fence and 44/44 without, 50/50 with reads.once and 49/49 without (2026-12-18). The gap is which sheets each
  arm ran, not the pieces. Neither costs quality.
- Rows pool repo copies (memory facts: the copy is a hidden variable); only `--paired` rows control for it.

Rebuild: `python -B workshop/bench/benchGHM.py --favourites` prints the arm table from usage.txt as it stands
(selftest: `bench --favourites`); `--odds` and `--rent` are the cross-checks.
