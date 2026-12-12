"""dsr_recipe_check - does a deflated-Sharpe gate's OWN choice of trial variance V and trial count N keep its promise?

A deflated Sharpe is Phi((sr - sqrt(V) * E[max of N]) * sqrt(T-1) / den). The formula is right in every copy; what goes
wrong is the RECIPE that picks V and N. Two recipes in the 2026-11-07 session were wrong and their tests passed:
  - wild/fire.py:210 and wild/apex.py:202 took V = var([sr, 0]) = sr^2/4, so DSR >= 0.5 iff E[max_N] <= 2, i.e.
    n_tried <= 25, whatever sr and T were (review finding 5);
  - wild/observatory.py:113 took V across all 560 rows (correlation already discounted) AND N = participation ratio
    (discounted again): on no-edge rows P(DSR >= 0.95) was 0.385, not about 0.02 (review finding 8).

Two modes, pure stdlib:
  recipe  at each rho of --rho (default 0, 0.1, 0.5; a recipe's verdict is its worst across them) simulate K
          equicorrelated zero-edge strategies, SR_i = (sqrt(rho) f + sqrt(1-rho) e_i) / sqrt(T), apply each recipe
          to the best row, report P(DSR>=0.5) and P(DSR>=0.95) with Wilson bounds, and probe the recipe for dead
          inputs, then plant one real edge (t = --edge) among the K rows and measure how often the recipe passes it.
          Verdict CALIBRATED / LENIENT / STRICT / DEGENERATE (or UNDEFINED when the recipe gives no DSR, UNASSESSED
          when nothing is proven wrong but the evidence cannot clear it: a step plateau, or Wilson bounds too wide).
          CALIBRATED means only: not lenient under this null, every input live, and not materially less power on the
          planted edge than the no-credit reference 1/T+N, each shown by the Wilson bounds, not merely not refuted.
          It is not proof the recipe is right for your data.
  probe   import a gate callable (module:function or path.py:function), sweep each named input over a log grid at every
          base cell of the other inputs, bisect each verdict flip. Each input is LIVE, DEAD_INPUT (never flips the
          verdict), SOLE_DETERMINANT (flips it at the identical place in every cell), CAPPED (its value is frozen over
          a stretch at one end of the grid on the lenient side, e.g. N = min(n, 25); a floor max(20, n) is not) or
          UNASSESSED (frozen over a stretch with the value moving on both sides or neither: a step, whose direction
          cannot be read, 10**ceil(log10 n) and 10**floor(log10 n) look alike). A value equal to the gate's own extreme
          output (a clipped output) is not a plateau. The cwd is put on sys.path, and a path.py inside a package
          is imported by its dotted name, so relative imports resolve (`probe wild.rigor:dsr` from the root).

    python dsr_recipe_check.py recipe [--K 560 --rho 0,0.1,0.5 --T 400 --reps 400 --seed 7 --blocks 1] [--recipe X]
    python dsr_recipe_check.py probe dsr_recipe_check:prefix_fire --input sr=0.01,0.1,0.3 --input T=200,1000,5000 \
        --input n=10,20,25,30,100 --int T,n [--range n=2:1000] [--threshold 0.5] [--fixed skew=0]
    python dsr_recipe_check.py probe --spec grid.json      # {"target", "inputs", "integer", "range", "fixed", ...}
    python dsr_recipe_check.py --selftest
Exit 0 when every recipe is CALIBRATED / every probed input LIVE; exit 2 when the rest are only UNASSESSED (a step
plateau whose direction cannot be read, or too few reps to rule a leak out); exit 1 otherwise. At threshold 0.5 a DSR gate
that takes V as a fixed input has T DEAD by construction (the verdict is the sign of sr - sqrt(V) E[max N]): probe it
at --threshold 0.95 too. Recipe mode sweeps n over 2..max(1000, 2K).
A user recipe is fn(ctx) -> (judged_sr, V, N) or (V, N); ctx = {sharpes, best, T, K, rho, pr, labels}. labels is a
list of cluster ids, one per row, never None (block ids in the simulation; each row its own id in the probe). N may be
a float: it is used as given, as rigor.dsr does, never truncated. ctx["best"] is always the argmax of sharpes (in the
probe the judged sr is the best of n rows), so a recipe may read it or take the argmax itself.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import itertools
import json
import math
import os
import random
import sys
import tempfile
from statistics import NormalDist

N01 = NormalDist()
EULER = 0.5772156649015329
NAN = float("nan")


# ------------------------------------------------------------------------------------------------ the shared formula

def expected_max(n: float) -> float:
    """E[max of n iid N(0,1)], the Bailey-Lopez de Prado approximation every copy of the DSR uses."""
    return (1 - EULER) * N01.inv_cdf(1 - 1 / n) + EULER * N01.inv_cdf(1 - 1 / (n * math.e))


def dsr(sr: float, T: float, V: float, N: float, skew: float = 0.0, kurt: float = 3.0) -> float:
    """Deflated Sharpe of a per-bar Sharpe sr over T bars against N trials of Sharpe variance V. NaN when undefined."""
    if not all(map(math.isfinite, (sr, T, V, N))) or N < 2 or V <= 0 or T < 3:
        return NAN
    sr0 = math.sqrt(V) * expected_max(N)                 # N as given (float allowed), as rigor.dsr; no truncation
    den = math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr * sr, 1e-12))
    return N01.cdf((sr - sr0) * math.sqrt(T - 1) / den)


def _var(xs) -> float:
    n = len(xs)
    if n == 0:
        return 0.0
    m = sum(xs) / n
    return sum((x - m) ** 2 for x in xs) / n          # population variance, as np.var


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n <= 0:
        return NAN, NAN, NAN
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return p, max(0.0, c - h), min(1.0, c + h)


def participation_ratio(K: int, rho: float, blocks: int = 1) -> float:
    """N^2 / sum c_ij^2 for K rows in `blocks` equal blocks of within-block correlation rho (0 across blocks)."""
    m = K / blocks
    return K / (1 + (m - 1) * rho * rho)


# ------------------------------------------------------------------------------------------------ the gates of record

def prefix_fire(sr: float, T: float, n: float) -> float:
    """Stdlib copy of wild/fire.py:210 before commit 979fd041: backtest.deflated_sharpe(np.array([sr, 0.0]), zeros,
    3s, T, n_tried)[0], whose trial variance is np.var([sr, 0]) = sr^2/4 (wild/apex.py:202 built the same)."""
    return dsr(sr, T, _var([sr, 0.0]), int(n))


def fixed_fire(sr: float, T: float, n: float) -> float:
    """The fixed G1 call, V = 1/T (the variance of a skill-less Sharpe). wild/apex.py:203 after 979fd041 is exactly
    rigor.dsr(sr, T, 0, 3, 1/T, n_tried); wild/fire.py:255 passes the measured skew and kurtosis instead of 0, 3, so
    this copy is fire's call for normal returns. The recipe (V, N) is the same in both, which is what is probed."""
    return dsr(sr, T, 1.0 / T, int(n))


# ------------------------------------------------------------------------------------------------ built-in recipes

def r_pair(ctx):
    sr = ctx["sharpes"][ctx["best"]]
    return sr, _var([sr, 0.0]), ctx["K"]


def r_xs_pr(ctx):
    sr = ctx["sharpes"][ctx["best"]]
    return sr, _var(ctx["sharpes"]), int(round(max(2.0, ctx["pr"])))


def r_xs_n(ctx):
    sr = ctx["sharpes"][ctx["best"]]
    return sr, _var(ctx["sharpes"]), ctx["K"]


def r_inv_t(ctx):
    return ctx["sharpes"][ctx["best"]], 1.0 / ctx["T"], ctx["K"]


def r_cluster(ctx):
    """Lopez de Prado's clustered DSR: judge the representative (Sharpe of the equal-weight book) of the cluster that
    holds the selected row against V across the representatives and N = number of clusters. A singleton cluster is
    its own row, so with every row its own cluster this is the selected row against V across rows, N = rows."""
    labels = ctx["labels"]
    groups: dict = {}
    for s, g in zip(ctx["sharpes"], labels):
        groups.setdefault(g, []).append(s)
    rho = ctx["rho"]
    rep = {g: sum(v) / len(v) / math.sqrt(rho + (1 - rho) / len(v)) if len(v) > 1 else v[0] for g, v in groups.items()}
    reps = list(rep.values())
    return rep[labels[ctx["best"]]], _var(reps), len(reps)


RECIPES = {"pair": r_pair, "xs+PR": r_xs_pr, "xs+N": r_xs_n, "1/T+N": r_inv_t, "cluster": r_cluster}


def _load(target: str):
    mod, _, fn = target.rpartition(":")
    if not mod or not fn:
        raise SystemExit(f"need module:function or path.py:function, got {target!r}")
    if mod.endswith(".py"):
        # A file inside a package (its folder has __init__.py) is imported by its dotted name from the top package's
        # parent, so its relative imports (wild/*.py: `from .data import Bars`) resolve. A loose file loads directly.
        path = os.path.abspath(mod)
        root, parts = os.path.dirname(path), [os.path.splitext(os.path.basename(path))[0]]
        while os.path.isfile(os.path.join(root, "__init__.py")):
            parts.insert(0, os.path.basename(root))
            root = os.path.dirname(root)
        if len(parts) > 1:
            if root not in sys.path:
                sys.path.insert(0, root)
            m = importlib.import_module(".".join(parts))
        else:
            spec = importlib.util.spec_from_file_location("_probe_target", path)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
    else:
        if mod == "dsr_recipe_check":
            return globals()[fn]
        cwd = os.getcwd()                    # `probe wild.rigor:dsr` from the repo root: sys.path[0] is this folder
        if cwd not in sys.path:
            sys.path.insert(0, cwd)
        m = importlib.import_module(mod)
    return getattr(m, fn)


def _apply(recipe, ctx) -> tuple[float, float]:
    out = recipe(ctx)
    sr, V, N = (ctx["sharpes"][ctx["best"]], *out) if len(out) == 2 else out
    return dsr(sr, ctx["T"], V, N), N


# ------------------------------------------------------------------------------------------------ probe (dead inputs)

def _call(gate, kw):
    """The gate's raw output: a bool, a float, or None when it raises one of the math errors or returns NaN."""
    try:
        v = gate(**kw)
    except (ValueError, ZeroDivisionError, OverflowError):
        return None
    if isinstance(v, bool):
        return v
    v = float(v)
    return None if math.isnan(v) else v


def _verdict(gate, kw, threshold):
    v = _call(gate, kw)
    return v if v is None or isinstance(v, bool) else v >= threshold


CAP_SPAN = 4.0      # a value frozen (not at 0 or 1) over >= 4 grid points spanning >= this factor is a CAPPED input


def _plateaus(pts, extremes=()) -> list:
    """Every run of >= 4 consecutive grid points spanning a factor >= CAP_SPAN with one identical numeric value. Each is
    (lo, hi, side), side "lenient", "strict" or "unknown" (the gate passes at value >= threshold):
      - one outside neighbour: "lenient" when the frozen value is HIGHER than the trend outside it would give, i.e. a
        plateau at the top end with the value falling into it (N = min(n, 25)) or at the bottom end with the value
        rising out of it; otherwise "strict" (a floor max(20, n): bottom end, value falling out of it, only fails more);
      - neighbours on both sides (a step: N = 10**floor(log10 n) and 10**ceil(log10 n) give the same picture, one
        lenient and one strict) or none (the whole sweep frozen): "unknown", since which way the trend runs under the
        plateau cannot be seen from outside the gate.
    Skipped, not plateaus: a saturated probability (a cdf far in a tail is 0.0, 1.0 or 1 - 1e-16 whatever the input,
    so values within 1e-9 of 0 or 1) and a value equal to the gate's own largest or smallest output over the whole
    probe (`extremes`): that is a clip of the OUTPUT (min(max(d, 1e-6), 1 - 1e-6), a z-score clipped at +-8), and an
    output clip at a constant c either never changes a verdict or makes every verdict the same, which DEAD_INPUT
    catches. An input cap is not at the gate's extreme: values outside the plateau lie on both sides of it."""
    out, i = [], 0
    ext = [e for e in extremes if e is not None]
    while i < len(pts):
        j = i
        g0, v0 = pts[i]
        if isinstance(v0, bool) or abs(v0) < 1e-9 or abs(v0 - 1) < 1e-9 or \
                any(abs(v0 - e) <= 1e-12 * max(1.0, abs(e)) for e in ext):
            i += 1
            continue
        while j + 1 < len(pts) and not isinstance(pts[j + 1][1], bool) and \
                abs(pts[j + 1][1] - v0) <= 1e-12 * max(1.0, abs(v0)):
            j += 1
        if j - i >= 3 and pts[j][0] / g0 >= CAP_SPAN:
            left = pts[i - 1][1] if i > 0 and not isinstance(pts[i - 1][1], bool) else None
            right = pts[j + 1][1] if j + 1 < len(pts) and not isinstance(pts[j + 1][1], bool) else None
            if left is not None and right is None:          # top end: lenient if the value was falling into it
                side = "lenient" if left > v0 else "strict"
            elif right is not None and left is None:        # bottom end: lenient if the value rises out of it
                side = "lenient" if right > v0 else "strict"
            else:
                side = "unknown"
            out.append((g0, pts[j][0], side))
        i = j + 1
    return out


def _frozen(pts, extremes=(), side="lenient") -> tuple | None:
    """The widest plateau of the given side (see _plateaus) as (lo, hi), or None."""
    best = None
    for lo, hi, s in _plateaus(pts, extremes):
        if s == side and (best is None or hi / lo > best[1] / best[0]):
            best = (lo, hi)
    return best


def _bisect(gate, kw, name, a, b, va, integer, threshold):
    for _ in range(60):
        if (integer and b - a <= 1) or (not integer and b / a - 1 < 1e-9):
            break
        mid = (a + b) // 2 if integer else math.sqrt(a * b)
        vm = _verdict(gate, {**kw, name: mid}, threshold)
        if vm is None:
            break
        a, b = (mid, b) if vm == va else (a, mid)
    return a, b


def probe(gate, inputs: dict, integer=(), ranges=None, threshold=0.5, points=41, fixed=None) -> dict:
    """For each input: sweep a log grid at every base cell (product of the other inputs' values), bisect flips.
    All sweeps are taken first, so a plateau can be compared with the gate's extreme outputs over the whole probe."""
    ranges, fixed, out, sweeps = ranges or {}, fixed or {}, {}, {}
    for name, vals in inputs.items():
        isint = name in integer
        lo, hi = ranges.get(name, (min(vals) / 10, max(vals) * 10))
        if isint:
            lo, hi = max(1, math.floor(lo)), max(2, math.ceil(hi))
        grid = [lo * (hi / lo) ** (i / (points - 1)) for i in range(points)]
        if isint:
            grid = sorted({int(round(g)) for g in grid})
        others = [k for k in inputs if k != name]
        rows = []
        for combo in itertools.product(*(inputs[k] for k in others)):
            base = {**fixed, **dict(zip(others, combo))}
            raw = [(g, _call(gate, {**base, name: g})) for g in grid]
            rows.append((combo, base, [(g, v) for g, v in raw if v is not None]))
        sweeps[name] = (isint, others, rows)
    nums = [v for _, _, rows in sweeps.values() for _, _, raw in rows for _, v in raw if not isinstance(v, bool)]
    extremes = (max(nums), min(nums)) if nums else ()
    for name, (isint, others, rows) in sweeps.items():
        cells = []
        for combo, base, raw in rows:
            vs = [(g, v if isinstance(v, bool) else v >= threshold) for g, v in raw]
            flips = [(a, b, va) for (a, va), (b, vb) in zip(vs, vs[1:]) if va != vb]
            bounds = [_bisect(gate, base, name, a, b, va, isint, threshold) for a, b, va in flips]
            cells.append({"cell": dict(zip(others, combo)), "bounds": bounds, "evaluated": len(vs),
                          "frozen": _frozen(raw, extremes), "unknown": _frozen(raw, extremes, "unknown")})
        first = [c["bounds"][0] if c["bounds"] else None for c in cells]
        if all(c["evaluated"] == 0 for c in cells):
            state = "UNMEASURED"
        elif not any(c["bounds"] for c in cells):
            state = "DEAD_INPUT"
        elif all(f is not None for f in first) and len(cells) > 1 and all(
                (f == first[0]) if isint else abs(f[0] / first[0][0] - 1) < 1e-6 for f in first):
            state = "SOLE_DETERMINANT"
        elif any(c["frozen"] for c in cells):
            state = "CAPPED"
        elif any(c["unknown"] for c in cells):
            state = "UNASSESSED"
        else:
            state = "LIVE"
        out[name] = {"state": state, "cells": cells, "integer": isint, "others": others}
    return out


def _fmt_bound(name, b, isint):
    return f"between {name}={b[0]} and {name}={b[1]}" if isint else f"at {name}={math.sqrt(b[0] * b[1]):.4g}"


def report_probe(res: dict) -> list[str]:
    lines = []
    for name, r in res.items():
        cells, oth = r["cells"], ",".join(r["others"])
        if r["state"] == "SOLE_DETERMINANT":
            msg = f"crossing {_fmt_bound(name, cells[0]['bounds'][0], r['integer'])} in every ({oth}) cell " \
                  f"({len(cells)}/{len(cells)})"
        elif r["state"] == "DEAD_INPUT":
            msg = f"never flips the verdict in any of {len(cells)} ({oth}) cells"
        elif r["state"] == "UNMEASURED":
            msg = "no defined verdict anywhere on the grid"
        elif r["state"] == "CAPPED":
            fz = [c for c in cells if c["frozen"]]
            lo, hi = fz[0]["frozen"]
            msg = (f"value frozen over {name}={lo:.4g}..{hi:.4g} (no effect there) in {len(fz)}/{len(cells)} ({oth}) "
                   f"cells, e.g. {' '.join(f'{k}={v}' for k, v in fz[0]['cell'].items())}")
        elif r["state"] == "UNASSESSED":
            fz = [c for c in cells if c["unknown"]]
            lo, hi = fz[0]["unknown"]
            msg = (f"value frozen over {name}={lo:.4g}..{hi:.4g} in {len(fz)}/{len(cells)} ({oth}) cells, e.g. "
                   f"{' '.join(f'{k}={v}' for k, v in fz[0]['cell'].items())}, with the value moving on both sides of "
                   f"the stretch (a step) or on neither: a round-down (lenient) and a round-up (strict) look the same "
                   f"from outside, so the input is not judged")
        else:
            n_fl = sum(1 for c in cells if c["bounds"])
            msg = f"flips in {n_fl}/{len(cells)} ({oth}) cells; first crossing per cell:"
        lines.append(f"  {name:<6} {r['state']:<17} {msg}")
        if r["state"] == "LIVE":
            for c in cells:
                cell = " ".join(f"{k}={v}" for k, v in c["cell"].items())
                b = _fmt_bound(name, c["bounds"][0], r["integer"]) if c["bounds"] else "no flip"
                lines.append(f"           {cell:<24} {b}")
    return lines


# ------------------------------------------------------------------------------------------------ recipe mode

def _null_below(m: int, x: float) -> list:
    """m deterministic null z-scores conditioned on lying below x: the quantiles (i + 0.5) / m of N(0,1) truncated
    above at x, so each is strictly below x and the row judged at x is the best row whatever x is."""
    c = N01.cdf(x)
    return [N01.inv_cdf((i + 0.5) / m * c) for i in range(m)] if m > 0 else []


def recipe_gate(recipe, rho: float):
    """The recipe as a gate of (sr, T, n): the judged row sr is the BEST of n rows, the other n-1 being deterministic
    null-quantile Sharpes truncated below sr. Plain (untruncated) quantiles put the null maximum above a small sr, so a
    recipe that finds the best row itself (max(sharpes), as observatory's argmax does) judged that maximum instead and
    read sr and T DEAD on a clean recipe; ctx["best"] and argmax(sharpes) now name the same row."""
    def gate(sr, T, n):
        n = int(n)
        sh = [z / math.sqrt(T) for z in _null_below(n - 1, sr * math.sqrt(T))] + [sr]
        ctx = {"sharpes": sh, "best": len(sh) - 1, "T": T, "K": n, "rho": rho,
               "pr": participation_ratio(n, rho), "labels": list(range(n))}      # each row its own cluster
        return _apply(recipe, ctx)[0]
    return gate


PROBE_GRID = {"sr": [0.01, 0.1, 0.3], "T": [200, 1000, 5000], "n": [10, 20, 25, 30, 100]}


def probe_recipe(recipe, rho: float, K: int) -> dict:
    """Probe a recipe as a gate of (sr, T, n) on PROBE_GRID, sweeping n over 2..max(1000, 2K): a cap at or just
    below the simulated K (N = min(K, 2000) at K = 5000) must fall inside the sweep to be seen as CAPPED."""
    return probe(recipe_gate(recipe, rho), PROBE_GRID, integer=("T", "n"), ranges={"n": (2, max(1000, 2 * K))})


DEGENERATE_STATES = ("DEAD_INPUT", "SOLE_DETERMINANT", "CAPPED")
REFERENCE = "1/T+N"          # no credit for correlation: the power yardstick a recipe must not fall detectably below


def simulate(recipes: dict, K=560, rho=0.5, T=400, reps=400, seed=7, blocks=1, edge=6.0) -> dict:
    """Null: K zero-edge rows. Power: the same world with row 0 given a real per-bar Sharpe edge/sqrt(T) (t = edge);
    power = P(the judged row is row 0 and DSR >= 0.95). The planted draws use their own generator (seed + 1), so the
    null figures do not depend on --edge. The reference recipe 1/T+N is always run for the power yardstick."""
    recipes = {**recipes, REFERENCE: recipes.get(REFERENCE, r_inv_t)}
    a, b, s = math.sqrt(rho), math.sqrt(1 - rho), math.sqrt(T)
    labels = [i * blocks // K for i in range(K)]
    pr = participation_ratio(K, rho, blocks)
    tally = {name: [0, 0, 0, 0.0, 0] for name in recipes}          # k50, k95, defined, sum N, planted passes
    for planted, rng in ((False, random.Random(seed)), (True, random.Random(seed + 1))):
        for _ in range(reps):
            f = [rng.gauss(0, 1) for _ in range(blocks)]
            sh = [(a * f[g] + b * rng.gauss(0, 1)) / s for g in labels]
            if planted:
                sh[0] += edge / s
            best = max(range(K), key=sh.__getitem__)
            ctx = {"sharpes": sh, "best": best, "T": T, "K": K, "rho": rho, "pr": pr, "labels": labels}
            for name, fn in recipes.items():
                d, N = _apply(fn, ctx)
                t = tally[name]
                if planted:
                    t[4] += best == 0 and not math.isnan(d) and d >= 0.95
                    continue
                t[3] += N
                if not math.isnan(d):
                    t[2] += 1
                    t[0] += d >= 0.5
                    t[1] += d >= 0.95
    out = {}
    for name, (k50, k95, ok, sn, kp) in tally.items():
        out[name] = {"p50": wilson(k50, ok), "p95": wilson(k95, ok), "defined": ok, "mean_N": sn / reps,
                     "power": wilson(kp, reps)}
    return out


P50_CAP = 0.6   # heuristic, not derived: at the 0.5 gate the best null row sits near SR0, so a sound recipe passes about
                # half of them; 0.6 is that plus slack for the E[max] approximation. Small K trips it (see SKILL.md).
STRICT_RATIO = 0.5  # heuristic too: STRICT when power's Wilson upper bound is below half the reference's Wilson lower
                # bound - a material loss (finding 5's recipe and V = 100/T score 0), not the few points an
                # edge-inflated cross-sectional V costs, which thousands of reps would otherwise call significant.
P95_UPPER = 2.0     # CALIBRATED needs evidence, not just no proof of a leak: the Wilson UPPER bound of P(DSR>=0.95) must
P50_SLACK = 0.15    # be at most 2 * alpha and that of P(DSR>=0.5) at most p50_cap + 0.15, and power's Wilson lower bound
                    # at least strict_ratio times the reference's upper bound; otherwise UNASSESSED (too few reps to
                    # tell). At 400 reps k = 0 gives an upper bound of 0.0095; 10 reps give 0.278, which proves nothing.


def judge(sim: dict, probes: dict, alpha=0.05, p50_cap=P50_CAP, strict_ratio=STRICT_RATIO) -> dict:
    """DEGENERATE: any of sr, T, n never moves the verdict (DEAD_INPUT), alone decides it (SOLE_DETERMINANT) or has a
    stretch where it does not move the value at all (CAPPED, e.g. N = min(K, 25)) - a hard-coded trial count
    `return 1/T, 560` is n DEAD even when the simulated K happens to equal the constant. LENIENT: passes too many
    no-edge bests. STRICT: materially less power on the planted edge than 1/T+N (Wilson upper
    bound below strict_ratio times the reference's Wilson lower bound). UNASSESSED: none of those is proven, but an
    input's plateau has no readable direction (a step) or the Wilson intervals are too wide to rule out a leak or a
    power loss (too few reps). Only recipes that were asked for are judged."""
    ref = sim.get(REFERENCE, {}).get("power")
    out = {}
    for name, r in sim.items():
        pr = probes.get(name)
        if pr is None:
            continue
        bad = [k for k in ("sr", "T", "n") if pr.get(k, {}).get("state") in DEGENERATE_STATES]
        if bad:
            v = "DEGENERATE"
        elif r["defined"] == 0:
            v = "UNDEFINED"
        elif r["p95"][1] > alpha or r["p50"][1] > p50_cap:
            v = "LENIENT"
        elif ref is not None and name != REFERENCE and r["power"][2] < strict_ratio * ref[1]:
            v = "STRICT"
        elif any(pr.get(k, {}).get("state") == "UNASSESSED" for k in ("sr", "T", "n")) \
                or r["p95"][2] > P95_UPPER * alpha or r["p50"][2] > p50_cap + P50_SLACK \
                or (ref is not None and name != REFERENCE and r["power"][1] < strict_ratio * ref[2]):
            v = "UNASSESSED"
        else:
            v = "CALIBRATED"
        out[name] = v
    return out


def run_recipe_mode(recipes, K, rho, T, reps, seed, blocks, alpha=0.05, quiet=False, edge=6.0, p50_cap=P50_CAP,
                    strict_ratio=STRICT_RATIO):
    sim = simulate(recipes, K, rho, T, reps, seed, blocks, edge)
    probes = {name: probe_recipe(fn, rho, K) for name, fn in recipes.items()}
    verdicts = judge(sim, probes, alpha, p50_cap, strict_ratio)
    if not quiet:
        print(f"K={K} zero-edge rows, rho={rho}, blocks={blocks}, T={T}, {reps} reps, seed {seed}; "
              f"participation ratio {participation_ratio(K, rho, blocks):.2f}; power: one row planted at t={edge:g}, "
              f"reference {REFERENCE} power {sim[REFERENCE]['power'][0]:.3f} "
              f"[{sim[REFERENCE]['power'][1]:.3f},{sim[REFERENCE]['power'][2]:.3f}]")
        print(f"  {'recipe':<9} {'mean N':>7}  {'P(DSR>=0.5) [Wilson 95%]':<26} {'P(DSR>=0.95) [Wilson 95%]':<27} "
              f"{'power@0.95 [Wilson 95%]':<25} {'sr/T/n':<22} verdict")
        for name, r in sim.items():
            if name not in verdicts:
                continue
            p5, p9 = r["p50"], r["p95"]
            st = "/".join(probes[name][k]["state"].replace("_INPUT", "").replace("SOLE_DETERMINANT", "SOLE")
                          for k in ("sr", "T", "n"))
            fmt = lambda p: f"{p[0]:.3f} [{p[1]:.3f},{p[2]:.3f}]" if r["defined"] else "n/a"  # noqa: E731
            pw = r["power"]
            pws = f"{pw[0]:.3f} [{pw[1]:.3f},{pw[2]:.3f}]"
            print(f"  {name:<9} {r['mean_N']:>7.1f}  {fmt(p5):<26} {fmt(p9):<27} {pws:<25} {st:<22} {verdicts[name]}")
        for name, v in verdicts.items():
            if v == "DEGENERATE":
                print(f"  {name}: dead-input probe of the recipe as a gate of (sr, T, n):")
                print("\n".join(report_probe(probes[name])))
    return sim, probes, verdicts


DEFAULT_RHOS = (0.0, 0.1, 0.5)   # one rho cannot certify a recipe: a fixed undercount of N (sqrt(K), min(K, 25)) hides
                                 # at rho 0.5 and leaks at rho 0; the participation-ratio N of finding 8 does the reverse
SEVERITY = ("DEGENERATE", "LENIENT", "STRICT", "UNDEFINED", "UNASSESSED", "CALIBRATED")      # worst first


def sweep_recipes(recipes, K, rhos, T, reps, seed, blocks, alpha=0.05, quiet=False, edge=6.0, p50_cap=P50_CAP,
                  strict_ratio=STRICT_RATIO):
    """run_recipe_mode at every rho; a recipe's verdict is its worst one across them. Returns ({rho: (sim, probes,
    verdicts)}, {recipe: worst verdict})."""
    per = {}
    for rho in rhos:
        per[rho] = run_recipe_mode(recipes, K, rho, T, reps, seed, blocks, alpha, quiet, edge, p50_cap, strict_ratio)
    worst = {name: min((per[r][2][name] for r in rhos), key=SEVERITY.index) for name in per[rhos[0]][2]}
    if not quiet and len(rhos) > 1:
        print(f"worst verdict across rho {', '.join(f'{r:g}' for r in rhos)}:")
        for name, w in worst.items():
            print(f"  {name:<9} {w:<11} ({' / '.join(per[r][2][name] for r in rhos)})")
    return per, worst


# ------------------------------------------------------------------------------------------------ selftest

def _t_hardcoded_n(ctx):                         # the 'no deflation' family: the trial count is a constant
    return 1.0 / ctx["T"], 560


def _t_wide_v(ctx):                              # 100x the luck variance (10x its sd): never lenient, kills real edges
    return 100.0 / ctx["T"], ctx["K"]


def _t_reads_labels(ctx):                        # a cluster-style user recipe that iterates ctx["labels"]
    groups: dict = {}
    for s, g in zip(ctx["sharpes"], ctx["labels"]):
        groups.setdefault(g, []).append(s)
    return 1.0 / ctx["T"], max(2, len(groups)) if len(groups) > 1 else ctx["K"]


def _t_sqrt_n(ctx):                              # undercount: N = sqrt(K) (23.7 at K=560), every input still live
    return 1.0 / ctx["T"], max(2.0, math.sqrt(ctx["K"]))


def _t_capped_n(ctx):                            # undercount: N = min(K, 25), n frozen above 25
    return 1.0 / ctx["T"], min(ctx["K"], 25)


def _t_capped_2000(ctx):                         # a mild cap that only bites at large K: N = min(K, 2000)
    return 1.0 / ctx["T"], min(ctx["K"], 2000)


def _t_own_max(ctx):                             # a clean 1/T+N that finds the best row itself, as observatory does
    return max(ctx["sharpes"]), 1.0 / ctx["T"], ctx["K"]


def _t_sorted_xs(ctx):                           # a clean xs+N that reads the best as the last sorted Sharpe
    s = sorted(ctx["sharpes"])
    return s[-1], _var(s), ctx["K"]


def _t_floor_n(ctx):                             # a conservative floor: never deflate for fewer than 20 trials
    return 1.0 / ctx["T"], max(20, ctx["K"])


def _t_floor_gate(sr, T, n):                     # the same floor as a plain gate
    return dsr(sr, T, 1.0 / T, max(20, int(n)))


def _t_fixed_v_gate(sr, n_obs, n_trials, var_trials, skew=0.0, kurt=3.0):   # stdlib copy of wild/rigor.py:dsr
    return dsr(sr, n_obs, var_trials, n_trials, skew, kurt)


def _t_capped_gate(sr, T, n):                    # the same cap as a plain gate
    return dsr(sr, T, 1.0 / T, min(int(n), 25))


def _t_clipped_gate(sr, T, n):                   # a clean 1/T+N gate whose OUTPUT is clipped away from 0 and 1
    return min(max(dsr(sr, T, 1.0 / T, int(n)), 1e-6), 1 - 1e-6)


def _t_zclip_gate(sr, T, n):                     # a clean deflated z-score clipped at +-8 for display; verdict z >= 0
    return max(-8.0, min(8.0, (sr - math.sqrt(1.0 / T) * expected_max(int(n))) * math.sqrt(T - 1)))


def _t_bucket_up(ctx):                           # conservative step: N rounded UP to a power of ten (N >= K always)
    return 1.0 / ctx["T"], 10 ** math.ceil(math.log10(ctx["K"]))


def _t_bucket_down(ctx):                         # lenient step: N rounded DOWN to a power of ten (100 at K = 560)
    return 1.0 / ctx["T"], max(2, 10 ** math.floor(math.log10(ctx["K"])))


def _t_double_v(ctx):                            # V across rows already discounts rho; (1 - rho) discounts it again
    return _var(ctx["sharpes"]) * (1 - ctx["rho"]), ctx["K"]


def _import_checks() -> list:
    """Probe targets inside a package that uses relative imports, by dotted name from the cwd and by file path."""
    out, old_cwd, old_path, old_bc = [], os.getcwd(), list(sys.path), sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = os.path.join(tmp, "_drc_pkg")
            os.mkdir(pkg)
            for name, text in (("__init__.py", ""), ("data.py", "K = 3\n"),
                               ("gate.py", "from .data import K\n\ndef g(x):\n    return x * K\n")):
                with open(os.path.join(pkg, name), "w") as fh:
                    fh.write(text)
            for label, target, cwd in (("dotted name from the cwd", "_drc_pkg.gate:g", tmp),
                                       ("file path", os.path.join(pkg, "gate.py") + ":g", old_cwd)):
                for k in [k for k in sys.modules if k.startswith("_drc_pkg")]:
                    del sys.modules[k]
                sys.path[:] = [p for p in old_path if p not in ("", ".")]
                os.chdir(cwd)
                try:
                    got = _load(target)(2)
                    out.append((f"probe imports a package gate with relative imports by {label}: g(2) = {got}", got == 6))
                except BaseException as e:                       # noqa: BLE001 - SystemExit / ImportError alike
                    out.append((f"probe imports a package gate with relative imports by {label}: "
                                f"{type(e).__name__}: {e}", False))
                finally:
                    os.chdir(old_cwd)
    finally:
        for k in [k for k in sys.modules if k.startswith("_drc_pkg")]:
            del sys.modules[k]
        sys.path[:] = old_path
        sys.dont_write_bytecode = old_bc
    return out


def _selftest() -> int:
    checks = []
    extra = {"const-n": _t_hardcoded_n, "100/T+N": _t_wide_v, "labels": _t_reads_labels, "own-max": _t_own_max,
             "sorted-xs": _t_sorted_xs, "floor-20": _t_floor_n, "bucket-up": _t_bucket_up, "double-V": _t_double_v}
    sim, probes, v = run_recipe_mode({**RECIPES, **extra}, 560, 0.5, 400, 400, 7, 1)
    p = sim["xs+PR"]["p95"]
    checks.append((f"finding 8: 'xs+PR' (V across 560 rows, N = PR 3.98) passes {p[0]:.3f} of no-edge bests at 0.95 "
                   f"(review 0.385) and is LENIENT", 0.30 <= p[0] <= 0.48 and v["xs+PR"] == "LENIENT"))
    p = sim["xs+N"]["p95"]
    checks.append((f"finding 8's fix: 'xs+N' (N = 560) passes {p[0]:.3f} (review 0.02) and is CALIBRATED",
                   p[0] <= 0.05 and v["xs+N"] == "CALIBRATED"))
    ns = (10, 20, 25, 30, 100)
    hi = [round(prefix_fire(0.3, 5000, n), 3) for n in ns]
    lo = [round(prefix_fire(0.01, 200, n), 3) for n in ns]
    checks.append((f"finding 5: 'pair' at sr=0.3/T=5000 gives {hi} for n={list(ns)}",
                   hi == [1.0, 0.849, 0.512, 0.223, 0.0]))
    checks.append((f"finding 5: 'pair' at sr=0.01/T=200 gives {lo}", lo == [0.512, 0.503, 0.5, 0.498, 0.485]))
    checks.append(("'pair' is DEGENERATE in recipe mode", v["pair"] == "DEGENERATE"))
    checks.append((f"hard-coded N (return 1/T, 560) at K=560: n {probes['const-n']['n']['state']}, DEGENERATE although "
                   f"P(DSR>=0.95) = {sim['const-n']['p95'][0]:.3f}",
                   probes["const-n"]["n"]["state"] == "DEAD_INPUT" and v["const-n"] == "DEGENERATE"))
    checks.append((f"V = 100/T: P(DSR>=0.95) = {sim['100/T+N']['p95'][0]:.3f} but power {sim['100/T+N']['power'][0]:.3f} "
                   f"vs reference {sim['1/T+N']['power'][0]:.3f}: STRICT, not CALIBRATED",
                   v["100/T+N"] == "STRICT" and v["1/T+N"] == "CALIBRATED"))
    lab, ref = sim["labels"], sim["1/T+N"]                 # one block -> one label group -> N = K, i.e. exactly 1/T+N
    checks.append((f"a user recipe that iterates ctx['labels'] runs in simulation and probe and, with one block, "
                   f"matches 1/T+N exactly (P95 {lab['p95'][0]:.3f}, power {lab['power'][0]:.3f}): {v['labels']}",
                   v["labels"] == "CALIBRATED" and lab["p95"] == ref["p95"] and lab["power"] == ref["power"]
                   and all(probes["labels"][k]["state"] == "LIVE" for k in ("sr", "T", "n"))))
    same = lambda a, b: all(sim[a][k] == sim[b][k] for k in ("p50", "p95", "power"))  # noqa: E731
    st = lambda n: "/".join(probes[n][k]["state"] for k in ("sr", "T", "n"))  # noqa: E731
    checks.append((f"a recipe that takes the best row itself (max(sharpes), 1/T, K) matches 1/T+N and is {v['own-max']} "
                   f"({st('own-max')}); xs+N written as sorted(sharpes)[-1] matches xs+N and is {v['sorted-xs']} "
                   f"({st('sorted-xs')}): the probe's judged row is the best row (were DEGENERATE: sr/T or n DEAD)",
                   v["own-max"] == "CALIBRATED" == v["sorted-xs"] and same("own-max", "1/T+N")
                   and same("sorted-xs", "xs+N")))
    flo = probe(_t_floor_gate, PROBE_GRID, integer=("T", "n"), ranges={"n": (2, 1000)})
    checks.append((f"a floor on N, max(20, n), reads n {flo['n']['state']} as a gate and {probes['floor-20']['n']['state']} "
                   f"as a recipe ({v['floor-20']}): a floor only makes small searches stricter, so it is not CAPPED "
                   f"(was CAPPED, DEGENERATE)", flo["n"]["state"] == "LIVE" == probes["floor-20"]["n"]["state"]
                   and v["floor-20"] == "CALIBRATED"))
    try:                                                   # a fixed undercount of N passes at rho 0.5, not at rho 0
        per, worst = sweep_recipes({"sqrt-K": _t_sqrt_n}, 560, DEFAULT_RHOS, 400, 400, 7, 1, quiet=True)
        at = {r: per[r][2]["sqrt-K"] for r in DEFAULT_RHOS}
        checks.append((f"N = sqrt(K) (an undercount): {at} across rho; worst {worst['sqrt-K']}, not CALIBRATED",
                       at[0.5] == "CALIBRATED" and at[0.0] == "LENIENT" and worst["sqrt-K"] == "LENIENT"))
    except Exception as e:                                 # noqa: BLE001 - a missing feature is a FAIL, not a crash
        checks.append((f"N = sqrt(K) judged across rho: {type(e).__name__}: {e}", False))
    cap = probe(_t_capped_gate, PROBE_GRID, integer=("T", "n"), ranges={"n": (2, 1000)})
    rc = probe(recipe_gate(_t_capped_n, 0.5), PROBE_GRID, integer=("T", "n"), ranges={"n": (2, 1000)})
    checks.append((f"N = min(n, 25): n is {cap['n']['state']} as a gate and {rc['n']['state']} as a recipe "
                   f"(value frozen above n=25), not LIVE", cap["n"]["state"] == "CAPPED" == rc["n"]["state"]))
    big = probe_recipe(_t_capped_2000, 0.5, 5000)          # the n sweep must reach past K, or a cap near K hides
    checks.append((f"N = min(K, 2000) probed at K=5000: n is {big['n']['state']} (the n sweep reaches 2K)",
                   big["n"]["state"] == "CAPPED"))
    rg = {"sr": [0.01, 0.1, 0.3], "n_obs": [200, 1000, 5000], "n_trials": [10, 25, 100]}
    fv = {"var_trials": 0.001, "skew": 0, "kurt": 3}
    lo5 = probe(_t_fixed_v_gate, rg, integer=("n_obs", "n_trials"), threshold=0.5, fixed=fv)
    hi9 = probe(_t_fixed_v_gate, rg, integer=("n_obs", "n_trials"), threshold=0.95, fixed=fv)
    checks.append((f"documented limit: a correct DSR gate with V passed fixed reads n_obs {lo5['n_obs']['state']} at "
                   f"threshold 0.5 (the sign of sr - SR0 ignores T) and {hi9['n_obs']['state']} at 0.95",
                   lo5["n_obs"]["state"] == "DEAD_INPUT" and lo5["sr"]["state"] == "LIVE"
                   and all(hi9[k]["state"] == "LIVE" for k in rg)))
    for fn, th in ((_t_clipped_gate, 0.5), (_t_clipped_gate, 0.95), (_t_zclip_gate, 0.0)):
        cl = probe(fn, PROBE_GRID, integer=("T", "n"), ranges={"n": (2, 1000)}, threshold=th)
        checks.append((f"a clean gate with a clipped output ({fn.__name__}, threshold {th}) reads "
                       f"{'/'.join(cl[k]['state'] for k in ('sr', 'T', 'n'))}: an output clip is not an input cap "
                       f"(was n CAPPED, exit 1)", all(cl[k]["state"] == "LIVE" for k in ("sr", "T", "n"))))
    bd = probe_recipe(_t_bucket_down, 0.5, 560)
    checks.append((f"N rounded up to a power of ten (never below K): n {probes['bucket-up']['n']['state']}, "
                   f"{v['bucket-up']} (was CAPPED, DEGENERATE, exit 1); rounded down: n {bd['n']['state']} (a step "
                   f"looks the same either way from outside)", probes["bucket-up"]["n"]["state"] == "UNASSESSED"
                   and v["bucket-up"] == "UNASSESSED" and bd["n"]["state"] == "UNASSESSED"))
    try:
        _, w0 = sweep_recipes({"bucket-down": _t_bucket_down}, 560, (0.0,), 400, 400, 7, 1, quiet=True)
        checks.append((f"N rounded down to a power of ten is still caught by its null rate: {w0['bucket-down']} at "
                       f"rho 0", w0["bucket-down"] == "LENIENT"))
    except Exception as e:                                 # noqa: BLE001
        checks.append((f"bucket-down at rho 0: {type(e).__name__}: {e}", False))
    thin = run_recipe_mode({"double-V": _t_double_v}, 560, 0.5, 400, 10, 7, 1, quiet=True)[2]["double-V"]
    checks.append((f"V = var(sharpes) * (1 - rho) (double discount): {v['double-V']} at 400 reps, {thin} at 10 reps "
                   f"(was CALIBRATED, exit 0: too few reps proves nothing)",
                   v["double-V"] == "LENIENT" and thin == "UNASSESSED"))
    ex = (_exit(["CALIBRATED", "UNASSESSED"], "CALIBRATED"), _exit(["UNASSESSED", "LENIENT"], "CALIBRATED"),
          _exit(["LIVE", "LIVE"], "LIVE"))
    checks.append((f"exit codes: UNASSESSED alone -> {ex[0]}, with a proven failure -> {ex[1]}, all good -> {ex[2]}",
                   ex == (2, 1, 0)))
    checks.extend(_import_checks())
    pre = probe(prefix_fire, PROBE_GRID, integer=("T", "n"), ranges={"n": (2, 1000)})
    nb = {tuple(c["bounds"][0]) for c in pre["n"]["cells"] if c["bounds"]}
    checks.append(("probe of the pre-fix fire call: sr DEAD_INPUT, T DEAD_INPUT, n SOLE_DETERMINANT between 25 and 26 "
                   "in all 9 (sr,T) cells",
                   pre["sr"]["state"] == "DEAD_INPUT" and pre["T"]["state"] == "DEAD_INPUT"
                   and pre["n"]["state"] == "SOLE_DETERMINANT" and nb == {(25, 26)} and len(pre["n"]["cells"]) == 9))
    fix = probe(fixed_fire, PROBE_GRID, integer=("T", "n"), ranges={"n": (2, 1000)})
    checks.append(("probe of the fixed fire call (V = 1/T): sr, T, n all LIVE",
                   all(fix[k]["state"] == "LIVE" for k in ("sr", "T", "n"))))
    print("pre-fix fire call (wild/fire.py:210 before 979fd041):")
    print("\n".join(report_probe(pre)))
    print("fixed fire call: " + ", ".join(f"{k} {fix[k]['state']}" for k in fix))
    ok = 0
    for msg, good in checks:
        ok += bool(good)
        print(("PASS " if good else "FAIL ") + msg)
    print(f"selftest {ok}/{len(checks)}")
    return 0 if ok == len(checks) else 1


# ------------------------------------------------------------------------------------------------ CLI

def _num(x: str):
    f = float(x)
    return int(f) if f.is_integer() and "." not in x and "e" not in x.lower() else f


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    ap = argparse.ArgumentParser(prog="dsr_recipe_check.py")
    sub = ap.add_subparsers(dest="mode", required=True)
    r = sub.add_parser("recipe")
    r.add_argument("--K", type=int, default=560)
    r.add_argument("--rho", default=",".join(f"{x:g}" for x in DEFAULT_RHOS),
                   help="comma list of within-block correlations; the verdict is the worst across them")
    r.add_argument("--T", type=int, default=400)
    r.add_argument("--reps", type=int, default=400)
    r.add_argument("--seed", type=int, default=7)
    r.add_argument("--blocks", type=int, default=1)
    r.add_argument("--alpha", type=float, default=0.05)
    r.add_argument("--edge", type=float, default=6.0, help="t-stat of the planted real edge for the power check")
    r.add_argument("--p50-cap", type=float, default=P50_CAP, help="LENIENT when P(DSR>=0.5)'s Wilson low is above it")
    r.add_argument("--strict-ratio", type=float, default=STRICT_RATIO,
                   help="STRICT when power's Wilson high is below this times the 1/T+N reference's Wilson low")
    r.add_argument("--recipe", action="append", help="built-in name or module:function (repeatable); default all")
    q = sub.add_parser("probe")
    q.add_argument("target", nargs="?")
    q.add_argument("--spec")
    q.add_argument("--input", action="append", default=[], help="name=v1,v2,...")
    q.add_argument("--int", default="", help="comma list of integer inputs")
    q.add_argument("--range", action="append", default=[], help="name=lo:hi (default min/10:max*10)")
    q.add_argument("--fixed", action="append", default=[], help="name=value passed unchanged")
    q.add_argument("--threshold", type=float, default=0.5)
    q.add_argument("--points", type=int, default=41)
    a = ap.parse_args(argv)
    if a.mode == "recipe":
        names = a.recipe or list(RECIPES)
        recipes = {n: RECIPES[n] if n in RECIPES else _load(n) for n in names}
        rhos = tuple(float(x) for x in a.rho.split(",") if x.strip())
        _, v = sweep_recipes(recipes, a.K, rhos, a.T, a.reps, a.seed, a.blocks, a.alpha, edge=a.edge,
                             p50_cap=a.p50_cap, strict_ratio=a.strict_ratio)
        return _exit(v.values(), "CALIBRATED")
    spec = json.load(open(a.spec)) if a.spec else {}
    target = a.target or spec.get("target")
    inputs = {k: list(v) for k, v in spec.get("inputs", {}).items()}
    for s in a.input:
        k, _, vals = s.partition("=")
        inputs[k] = [_num(x) for x in vals.split(",")]
    integer = set(spec.get("integer", [])) | {x for x in a.int.split(",") if x}
    ranges = {k: tuple(v) for k, v in spec.get("range", {}).items()}
    for s in a.range:
        k, _, v = s.partition("=")
        ranges[k] = tuple(float(x) for x in v.split(":"))
    fixed = dict(spec.get("fixed", {}))
    for s in a.fixed:
        k, _, v = s.partition("=")
        fixed[k] = _num(v)
    if not target or not inputs:
        raise SystemExit("probe needs a target (module:function) and at least one --input")
    res = probe(_load(target), inputs, integer, ranges, spec.get("threshold", a.threshold),
                spec.get("points", a.points), fixed)
    print(f"probe {target}: verdict = value >= {spec.get('threshold', a.threshold)}")
    print("\n".join(report_probe(res)))
    return _exit((r["state"] for r in res.values()), "LIVE")


def _exit(states, good) -> int:
    """0 when every state is good, 2 when the only others are UNASSESSED (not judged: say so), else 1."""
    states = list(states)
    return 0 if all(x == good for x in states) else 2 if all(x in (good, "UNASSESSED") for x in states) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
