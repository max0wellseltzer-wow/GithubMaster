---
name: dsr-recipe-check
description: Check the RECIPE a gate uses to pick a deflated Sharpe's trial variance V and trial count N, not the formula - simulate K correlated zero-edge strategies and measure how often the best one clears DSR 0.5 and 0.95 under each recipe, plant one real edge and measure how often the recipe passes it (Wilson bounds; CALIBRATED / LENIENT / STRICT / DEGENERATE, or UNASSESSED with exit 2 when too few reps or a step plateau leaves it undecided), across rho 0 / 0.1 / 0.5 (worst verdict wins), and probe any gate callable for inputs that never move its verdict (DEAD_INPUT, e.g. a hard-coded trial count), that alone decide it (SOLE_DETERMINANT, e.g. a deflated Sharpe verdict that depends only on the number of trials, "crossing between n=25 and n=26 in every (sr,T) cell") or that stop moving it past a cap (CAPPED, e.g. N = min(K, 25)). Use whenever code computes a deflated Sharpe, PSR, t-gate or kill rule whose V or N the code itself chooses (a gate, fire/apex G1, an observatory judge), whenever a gate is wired up or rewired, whenever an effective number of trials or participation ratio meets a deflated Sharpe (double counting correlation, the trial variance of the deflated Sharpe taken across correlated rows), and whenever a gate's null false-survivor rate comes out above nominal (on 2026-11-07 one recipe made the fire gate's verdict a function of n_tried alone, another passed 0.385 of no-edge bests at 0.95). Pairs with deflated-sharpe, dsr-after-trials, effective-trials, correlated-null, null-calibration-certificate, gate-registry and self-attacking-referee.
---

# dsr-recipe-check

The deflated Sharpe formula, `Phi((sr - sqrt(V) * E[max of N]) * sqrt(T-1) / den)`, was correct in every copy this
session. The two DSR bugs the PR #110 review confirmed were both in the **recipe**, the code's own choice of V and N,
and the unit tests passed in both cases:

- **Finding 5** (`wild/fire.py:210`, same at `wild/apex.py:202`). G1 called `deflated_sharpe(np.array([sr, 0.0]), ...)`,
  so `V = var([sr, 0]) = sr^2/4` and `SR0 = (sr/2) * E[max_N]`. That makes DSR >= 0.5 exactly when E[max_N] <= 2,
  which is n_tried <= 25, whatever sr and T are. A per-bar Sharpe of 0.3 over 5,000 bars (t about 21) tried 100 times
  scored 0.000. Sharpe 0.01 over 200 bars tried 20 times scored 0.503 and passed (review script `dsr_fire.py`). Fixed
  in 979fd041 to `V = 1/T` (now `wild/fire.py:255`, with the measured skew and kurtosis, and `wild/apex.py:203`, with
  0 and 3).
- **Finding 8** (`wild/observatory.py:113`). V was the cross-sectional variance of all 560 rows' Sharpes, which already
  removes their shared factor. N was then also shrunk to the participation ratio (5.5 in the committed run, passed as
  `int(round(...))`), which discounts the correlation a second time. On 560 equicorrelated (rho 0.5) no-edge rows,
  the best row cleared 0.95 in 0.385 of runs, against 0.02 with N = 560 (review script `review/v3/neff2.py`, 200
  reps, which prints both; the saved `review/neff.py` computes only the N = 560 side, and `neff_check.py` gave 0.40
  in 40 reps). Fixed in 979fd041 to N = rows tried. The ledger (part 3) says only that "the 8% was the gate leaking";
  this fix landed in 979fd041 together with #7, #9 and others, and only the combined result was measured (0 of 440
  null verdicts), so how much of the 8% this leak alone caused is not known. The ledger's part 2 records the switch
  to "5.5 effective" trials as a deliberate correction ("Both are corrected, and both numbers are printed side by
  side") and flags that "the trial counting changed after the results were seen. That is a forking path." It does not
  say why the smaller count was used; reading `effective-trials`' "print the deflated Sharpe at BOTH counts" as "use
  the smaller one" is a likely cause, not a recorded one.
  *Corrected 2026-11-07, after the gate fix: the combined 0 of 440 did not show the fix worked. After 979fd041 the
  gate passed nothing, not even a planted edge, so 0 was decided before any data. The cause was this fix's own
  recipe: N = all rows tried, with V still the spread of all ~560 rows of all 11 templates, which degenerate rows and
  a true effect inflate. ceee00de deflates each template within itself (N = its rows, V from its rows' correlations,
  on timing beyond each market's drift). On that gate the same nulls pass 2 of 220 (seeds 101-120 per a comment at
  `wild/runs/2026-11-07/address_four_limits_v3.py` line 60) and 3 of 220 (seeds 700-719), and the real 38 markets 3 of
  11 templates (560 rows tried; luck alone expects 0.10), all trend
  (`wild/runs/2026-11-07/address_four_limits_v3.log`, `observatory_weekly_38_v5_gate_fixed.txt`). Lesson for this
  check: after changing V or N, confirm on a planted edge that the gate can still pass something.*

## The tool (ships with this skill): `dsr_recipe_check.py`, pure stdlib, selftest 25/25 (about 2.7 s)

```
python dsr_recipe_check.py recipe                               # K=560 T=400, rho 0,0.1,0.5, 400 reps, all built-ins
python dsr_recipe_check.py recipe --blocks 8 --recipe xs+N --recipe mygate.py:my_recipe [--edge 6] \
    [--rho 0,0.1,0.5] [--p50-cap 0.6] [--strict-ratio 0.5]
python dsr_recipe_check.py probe mymod:gate --input sr=0.01,0.1,0.3 --input T=200,1000,5000 \
    --input n=10,20,25,30,100 --int T,n --range n=2:1000 [--threshold 0.5] [--fixed skew=0]
python dsr_recipe_check.py probe --spec grid.json                # {"target","inputs","integer","range","fixed",...}
python dsr_recipe_check.py --selftest
```

Probing a real gate, from the repo root (the cwd goes on `sys.path`; a file inside a package is imported by its
dotted name, so `wild/*.py`'s relative imports resolve; the target's own imports, numpy here, must be installed):

```
python skill-library/dsr-recipe-check/dsr_recipe_check.py probe wild.rigor:dsr --input sr=0.01,0.1,0.3 \
    --input n_obs=200,1000,5000 --input n_trials=10,25,100 --int n_obs,n_trials \
    --fixed skew=0 --fixed kurt=3 --fixed var_trials=0.001 --threshold 0.95   # wild/rigor.py:dsr works the same
```

Expected: sr, n_obs and n_trials all LIVE, exit 0. **Leave out `--threshold 0.95` and n_obs reads DEAD_INPUT (exit 1)
on this correct formula.** At the 0.5 gate, DSR >= 0.5 exactly when sr >= sqrt(V) * E[max N]; T only scales the
z-score, so with V passed as a constant T cannot move the verdict. That is a property of the probe, not a fault in the
gate: probe a gate that takes V as an input at 0.95 (or through a wrapper that builds V = 1/T) before calling a dead T
a bug.

The inputs are passed by keyword, so they must be the gate's own parameter names. A gate buried inside a larger
function (fire's G1, observatory's judge) is probed through a small wrapper of (sr, T, n) that rebuilds its V and N.

- **recipe** runs the whole check at every rho in `--rho` (default 0, 0.1, 0.5) and reports each recipe's **worst**
  verdict (DEGENERATE > LENIENT > STRICT > UNDEFINED > UNASSESSED > CALIBRATED). One rho cannot certify a recipe: N = sqrt(K) is
  CALIBRATED at rho 0.5 (P95 0.015) but LENIENT at rho 0 (P95 0.085, P50 1.000) and 0.1, while `xs+PR` (finding 8)
  is the reverse, CALIBRATED at rho 0 (PR = K) and LENIENT once rows correlate. At each rho it draws
  `SR_i = (sqrt(rho) f + sqrt(1-rho) e_i) / sqrt(T)` (with `--blocks B`, one factor per block). It applies each recipe to the
  best row and reports P(DSR>=0.5) and P(DSR>=0.95) with Wilson 95% bounds. It then
  redraws the world (own generator, so the null figures do not move) with row 0 given a real edge of t = `--edge`
  (default 6) and reports **power**: P(the judged row is row 0 and DSR>=0.95). It also probes the recipe as a gate of
  (sr, T, n). The built-in recipes are `pair` (finding 5), `xs+PR` (finding 8), `xs+N`, `1/T+N` and `cluster` (Lopez
  de Prado: the representative of the selected row's cluster against V across representatives, N = clusters).
  - A user recipe is `fn(ctx) -> (V, N)` or `(judged_sr, V, N)`, where ctx = {sharpes, best, T, K, rho, pr, labels}.
    `labels` is always a list of cluster ids, one per row, never None: block ids in the simulation, each row its own
    id in the probe. N may be a float and is used as given (as `rigor.dsr` does), never truncated. `best` is always
    the index of the largest Sharpe, so a recipe may read `ctx["best"]` or take the argmax itself (as observatory's
    `np.argmax(sr)` does): in the probe the judged sr is the best of n rows, the other n-1 being null-quantile
    Sharpes truncated below it. (Before this, plain quantiles put the null maximum above a small sr, and a clean
    `return max(ctx["sharpes"]), 1/T, K` read sr and T DEAD, DEGENERATE.)
  - **DEGENERATE**: any of sr, T, n is DEAD_INPUT, SOLE_DETERMINANT or CAPPED in the probe (N = min(K, 25) is n
    CAPPED: its value is frozen for every n above 25, higher than the trend would give). A floor such as
    `max(20, K)` is not CAPPED: it only makes small searches stricter. This catches a hard-coded trial
    count (`return 1/T, 560`, the "no deflation" family) even when the simulated K equals the constant and the null
    rate looks perfect, so recipe mode and probe mode agree on it.
  - **LENIENT**: the Wilson lower bound of P(DSR>=0.95) is above alpha (0.05), or that of P(DSR>=0.5) is above the
    p50 cap (0.6). The 0.6 is a heuristic, not derived: a sound recipe puts the best null row near SR0, so it passes
    about half of them at the 0.5 gate, and 0.6 adds slack for the E[max] approximation. **Small searches trip it**:
    `xs+N` with rho 0 and 3,000 reps gives P(DSR>=0.5) = 0.654 / 0.646 / 0.620 at K = 2 / 3 / 5 (LENIENT), while
    P(DSR>=0.95) is 0.036 / 0.010 / 0.002, below alpha (at K = 2, V across rows is the pair estimate). At K below
    about 10, read the 0.95 column and set `--p50-cap` deliberately.
  - **STRICT**: the Wilson upper bound of power is below `--strict-ratio` (0.5, also a heuristic) times the Wilson
    lower bound of the reference recipe `1/T+N` (no credit for correlation, always simulated as the yardstick).
    Over-strict recipes kill real edges: V = 100/T passes 0.000 of nulls and 0.000 of t = 6 edges.
  - **UNASSESSED** (exit 2): nothing above is proven, but the run cannot clear the recipe either. Either an input
    is UNASSESSED in the probe (a step plateau, below), or the evidence is too thin: the Wilson upper bound of
    P(DSR>=0.95) is above 2 x alpha (0.10), that of P(DSR>=0.5) is above the p50 cap + 0.15 (0.75), or power's Wilson
    lower bound is below `--strict-ratio` times the reference's upper bound. At the default 400 reps none of these
    trips on the built-ins (k = 0 gives an upper bound of 0.0095). At `--reps 10` every recipe not proven LENIENT is UNASSESSED: the
    double-discount recipe `V = var(sharpes) * (1 - rho), N = K` (LENIENT at 400 reps, P(DSR>=0.5) 0.823 at rho 0.5)
    was CALIBRATED with exit 0 at 10 and 30 reps before this status existed. Raise `--reps`.
  - **CALIBRATED**: none of the above, each bound on the right side. It means only "every input live, not lenient
    under this null, and not materially less powerful than 1/T+N on one planted edge". It is not proof the recipe
    suits your data.
  - **UNDEFINED**: the recipe never yields a DSR (for example `cluster` with one cluster).
- **probe** imports any gate (`module:function` or `path.py:function`). It returns a number compared with
  `>= threshold`, or a bool. NaN means no verdict. For each input it sweeps a 41-point log grid (default min/10 to
  max*10) at every base cell of the other inputs and bisects each flip. Each input is reported as **LIVE**,
  **DEAD_INPUT** (it never flips the verdict) or **SOLE_DETERMINANT** (the same boundary in every cell). For a LIVE
  input it prints the boundary for each cell. **CAPPED** (checked after the other two): in some cell the gate's
  value is exactly constant over at least 4 grid points spanning a factor of at least 4, so the input has no effect
  there, AND that frozen value is on the lenient side: higher than the trend outside the plateau would give (a cap
  such as `min(n, 25)`: value falling into a plateau at the top end, or rising out of one at the bottom end). A
  strict-side plateau at one end (a floor `max(20, n)`, whose frozen value at small n is lower than the trend) is
  not flagged; the input reads LIVE. **UNASSESSED** (exit 2): a plateau with the value moving on both sides of it
  (a step) or on neither (the whole sweep frozen in that cell), at a value that is not the gate's extreme. From
  outside the gate a round-down step (`10**floor(log10 n)`, lenient) and a round-up step (`10**ceil(log10 n)`,
  strict) give the same picture, so the input is not judged either way. Not plateaus at all: values within 1e-9 of 0
  or 1 (a probability saturates there whatever the input) and values equal to the gate's own largest or smallest
  output over the whole probe. The second is a clipped OUTPUT (`min(max(d, 1e-6), 1 - 1e-6)`, a z-score clipped at
  +-8), and clipping the output at a constant either never changes a verdict or makes every verdict the same, which
  DEAD_INPUT catches; an input cap is never at the gate's extreme, since the values next to it lie on both sides.
  A bool gate has no value to compare, so only DEAD / SOLE apply to it.
- Exit 0 when every recipe is CALIBRATED (every probed input LIVE); exit 2 when the rest are only UNASSESSED (not
  judged, and the output says why); exit 1 on any proven failure. So it can sit in a check once the probe's
  threshold suits the gate (a DSR gate with V passed fixed needs 0.95; see the example above).

The selftest replays the record and the review's cases:

| Check | Result |
|---|---|
| `xs+PR` (rho 0.5) | P(DSR>=0.95) = 0.365, Wilson [0.319, 0.413], which contains the review's 0.385. LENIENT. |
| `xs+N` | 0.003. The review measured 0.02 on return series with fitted moments; both are below nominal. Power 0.983. CALIBRATED. |
| `pair` | Reproduces [1.0, 0.849, 0.512, 0.223, 0.0] (sr 0.3, T 5000) and [0.512, 0.503, 0.5, 0.498, 0.485] (sr 0.01, T 200) for n = 10, 20, 25, 30, 100. DEGENERATE. |
| `return 1/T, 560` at K = 560 | n DEAD_INPUT, DEGENERATE (was CALIBRATED with exit 0 before the fix). |
| V = 100/T, N = K | P(DSR>=0.95) 0.000, power 0.000 against 0.877 for `1/T+N`. STRICT (was CALIBRATED). |
| A user recipe that iterates `ctx["labels"]` | Runs in simulation and probe (it crashed with `TypeError` when the probe passed None), and with one block it equals `1/T+N` exactly: same P95 and power, all inputs LIVE, CALIBRATED. |
| N = sqrt(K) across the default rho sweep | LENIENT / LENIENT / CALIBRATED at rho 0 / 0.1 / 0.5, worst LENIENT (was CALIBRATED with exit 0 at the old single rho 0.5). |
| N = min(n, 25), as a gate and as a recipe | n CAPPED in both (was LIVE, so the recipe was CALIBRATED). |
| `return max(ctx["sharpes"]), 1/T, K` and xs+N written as `sorted(sharpes)[-1], var, K` | Same P50 / P95 / power as `1/T+N` and `xs+N`, all inputs LIVE, CALIBRATED (were DEGENERATE: sr and T DEAD, or n DEAD, because the probe's null maximum outranked a small sr). |
| N = max(20, n), as a gate and as a recipe | n LIVE in both, recipe CALIBRATED (was n CAPPED, DEGENERATE, exit 1: a floor read as a cap). |
| A clean 1/T+N gate with its output clipped to [1e-6, 1 - 1e-6] (threshold 0.5 and 0.95), and a deflated z clipped at +-8 (threshold 0) | sr, T, n all LIVE (was n CAPPED, exit 1: in strong cells the clipped value is constant over the whole n sweep). |
| N = 10**ceil(log10 K) (never below K) | n UNASSESSED, verdict UNASSESSED, exit 2 (was CAPPED, DEGENERATE, exit 1). The round-down twin also reads n UNASSESSED in the probe, and is still caught: LENIENT at rho 0 on its null rate (P(DSR>=0.5) 0.963). |
| V = var(sharpes) * (1 - rho), N = K | LENIENT at 400 reps (rho 0.5), UNASSESSED at 10 reps (was CALIBRATED, exit 0). |
| Exit codes | UNASSESSED alone gives 2; with any proven failure, 1. |
| A gate in a package with relative imports | Imports by dotted name from the cwd and by file path (were `ModuleNotFoundError` and "attempted relative import with no known parent package"). Built in a temporary folder. |
| N = min(K, 2000) probed as a recipe at K = 5000 | n CAPPED (was LIVE: the n sweep stopped at 1000; it now runs to max(1000, 2K)). |
| A stdlib copy of `rigor.dsr` with `var_trials` fixed | n_obs DEAD_INPUT at threshold 0.5 and LIVE at 0.95 (pins the limit below). |
| Pre-fix fire call, probed | sr DEAD_INPUT, T DEAD_INPUT, and n SOLE_DETERMINANT, crossing between n=25 and n=26 in all 9 (sr, T) cells. |
| Fixed call, probed | All three inputs LIVE. |

With `--blocks 8`, worst across the default rhos: `xs+PR` is LENIENT (at rho 0.5, P(DSR>=0.5) = 0.975; CALIBRATED at
rho 0 and 0.1); `xs+N` and `1/T+N` are CALIBRATED at all three; `cluster` is STRICT at all three (at rho 0.5 it is
calibrated on the null, P95 0.005, but power 0.000): it judges the selected row's cluster book, which dilutes a
lone single-row edge by its cluster size. That is what a clustered DSR tests (does a cluster have edge), so use it only
when cluster-level edge is the claim.

## What it does NOT do

- The simulation uses normal Sharpe estimates (skew 0, kurtosis 3) and the model's participation ratio. Fat tails and
  sample-correlation noise are left to `correlated-null`, which runs the whole real pipeline on shuffled markets.
  Calibrate there too before believing a survivor.
- Power is measured for one planted edge size (`--edge`, a t-stat) in one row. It is a check against gross
  over-strictness, not a power curve. A recipe whose V is taken across rows is a little stricter because the edge
  inflates V (xs+N at `--rho 0 --K 20 --reps 3000`: power 0.961 against 0.992; at the default 400 reps, 0.948
  against 0.995); the strict ratio is set so that this does not trip.
- The equicorrelated world is one factor, so `cluster` is UNDEFINED there (one true cluster). Use `--blocks` to give
  it structure.
- The rho sweep is three equicorrelated (or `--blocks`) worlds, not every correlation structure. A recipe that is
  CALIBRATED at 0, 0.1 and 0.5 can still leak at a rho in between or under a structure the model lacks.
- CAPPED is judged by direction, and only at an end of the sweep: a plateau at one end that can only make the gate
  stricter (a floor on N at the bottom, a cap on the judged Sharpe at the top) is not flagged, on the reasoning that
  it cannot add false survivors; any power it costs is left to STRICT. A step in the middle of the sweep (rounding N
  to a power of ten, up or down) has no readable direction and gives UNASSESSED, exit 2, not a verdict: a
  conservative round-up is not cleared, and a lenient round-down is caught only by the null rates (it is, at
  K = 560, rho 0). A plateau shorter than a factor of 4 (`max(5, K)`, N rounded to the next 100 or the next power of
  2) is never flagged either way, so a small undercount such as N rounded down to the 100 (500 at K = 560) reads
  CALIBRATED; it barely moves E[max] and falls under the smooth-undercount limit below.
- A plateau whose value is the gate's own maximum or minimum output over the probe is treated as an output clip and
  skipped. A gate that ignores an input only in its strongest cell, and whose value there happens to be its overall
  maximum, is therefore not flagged in that cell (other cells still are).
- The null is simulated at one T (`--T`, default 400). A recipe that is lenient only at other sample lengths is
  caught only through the probe's dead or capped inputs, not the null rates: rerun with `--T` at the lengths you use.
- A recipe that sets N to the number of clusters is tested only with `--blocks B` (B > 1). In the default one-block
  world there is one cluster, and a recipe that then falls back to N = K is just 1/T+N: CALIBRATED there, LENIENT
  with `--blocks 8` at every rho (P(DSR>=0.95) 0.425 at rho 0, 0.223 at rho 0.5).
- SOLE_DETERMINANT depends on the grid: an input that flips at the same place in every probed cell reads SOLE even
  when the gate is sound (a minimum-history rule `T >= 250 and DSR` probed only at strong sr values). The default
  grid's sr = 0.01 avoids it for that rule; with a custom grid, include a cell where the other condition fails.
- In probe mode for a recipe, the other n-1 rows are deterministic null quantiles truncated below the judged sr,
  not a random draw. A recipe whose verdict depends on how those rows are spread (V across rows) is probed on that
  one idealised spread; the simulation is what measures it on random rows.
- CAPPED catches an exact plateau only. An input whose effect fades smoothly (the participation ratio approaching
  1/rho^2 as n grows, so N barely moves) still reads LIVE; the rho sweep and the null rates are what catch those.
- At threshold 0.5, T (n_obs) is DEAD_INPUT by construction for any DSR gate whose V is a fixed input rather than a
  function of T: the verdict is the sign of sr - sqrt(V) * E[max N], which T does not touch. Probe such gates at
  `--threshold 0.95` as well (or wrap them so V = 1/T) and read T from that run. Recipe mode is not affected for
  recipes whose V depends on T; a recipe that hard-codes V (`return 0.0025, K`) is DEGENERATE with T DEAD, as it should be.
- In recipe mode n is swept over 2..max(1000, 2K). A cap above 2K, or a smooth undercount, is left to the null rates.
- The sweep is logarithmic, so inputs must be positive. To probe a signed input, wrap it, for example as an offset.
- `fixed_fire` uses skew 0 and kurtosis 3: exactly `apex.py:203`, and `fire.py:255` for normal returns. The recipe
  (V, N) is the same in both, which is what the probe tests.
- A LIVE input is not proof that the gate is right, only that the input can move it. A gate is ARMED only after
  `gate-registry`'s planted-fault proof. For a generic judge (not a DSR), measure false alarms and power with
  `self-attacking-referee`.
