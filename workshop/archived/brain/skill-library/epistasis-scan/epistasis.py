"""epistasis - which toggles only work together? (backs the epistasis-scan skill).

Epistasis (Bateson 1909; Fisher 1918's statistical sense) is when one gene's effect depends on another's: the
double mutant is not the sum of the two single mutants. On a factorial grid of toggles / parameter levels the same
question is the two-factor interaction of a factorial ANOVA (Box, Hunter & Hunter, Statistics for Experimenters).

For every factor: main-effect sum of squares (and, for 2-level factors, the signed effect mean(high) - mean(low)).
For every pair A x B: interaction SS from the A x B table of means, df (a-1)(b-1), and for 2 x 2 the signed
interaction effect (y11 - y10 - y01 + y00) / 2. p-values come from an F-test against pure error when cells are
replicated, otherwise from a permutation null that shuffles the residuals of the additive (main-effects-only) model.
All pair p-values are then Benjamini-Hochberg corrected (fdr-control).

Design rules (checked, with a clear message): every pair of factors must show every level combination with the
same count (pairwise balance), otherwise the interaction is not estimable. In a 2-level fractional design an
interaction whose +-1 column equals another column (aliasing) is FLAGGED, because it cannot be told apart.

    from epistasis import scan
    rep = scan([({"stop": 0, "filter": 1, "lookback": 20}, 0.31), ...], q=0.10)
    rep["interactions"]  # ranked by p: pair, ss, effect, p, bh, aliased_with
    python epistasis.py --csv grid.csv --y outcome
    python epistasis.py --selftest
"""
from __future__ import annotations

import csv
import itertools
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
for _s in ("fdr-control", "heritability"):
    sys.path.insert(0, str(SK / _s))
from fdr import benjamini_hochberg  # noqa: E402
from heritability import f_sf  # noqa: E402


def _mean(v):
    return sum(v) / len(v)


def _check(runs):
    if len(runs) < 4:
        raise ValueError("need at least 4 runs")
    factors = sorted(runs[0][0])
    if len(factors) < 2:
        raise ValueError("need at least 2 factors")
    for s, y in runs:
        if sorted(s) != factors:
            raise ValueError(f"every run must set the same factors {factors}; got {sorted(s)}")
        if not isinstance(y, (int, float)) or y != y:
            raise ValueError("outcomes must be numbers")
    levels = {f: sorted({s[f] for s, _ in runs}, key=str) for f in factors}
    for f, lv in levels.items():
        if len(lv) < 2:
            raise ValueError(f"factor '{f}' never varies (one level only)")
    for a, b in itertools.combinations(factors, 2):
        cnt = {}
        for s, _ in runs:
            cnt[(s[a], s[b])] = cnt.get((s[a], s[b]), 0) + 1
        miss = [(x, z) for x in levels[a] for z in levels[b] if (x, z) not in cnt]
        if miss:
            raise ValueError(f"pair {a} x {b}: cell {a}={miss[0][0]}, {b}={miss[0][1]} has no runs - the interaction "
                             "is not estimable; use a full factorial or a resolution V fraction")
        if len(set(cnt.values())) != 1:
            raise ValueError(f"pair {a} x {b}: unbalanced (cell counts {sorted(set(cnt.values()))}); "
                             "equalise replicates or drop extra runs before scanning")
    return factors, levels


def _pair_ss(runs, a, b, la, lb, ys):
    m = _mean(ys)
    na, nb, n = len(la), len(lb), len(ys)
    cell = {}
    for (s, _), y in zip(runs, ys):
        cell.setdefault((s[a], s[b]), []).append(y)
    cm = {k: _mean(v) for k, v in cell.items()}
    am = {x: _mean([cm[(x, z)] for z in lb]) for x in la}
    bm = {z: _mean([cm[(x, z)] for x in la]) for z in lb}
    per = n / (na * nb)
    ss = per * sum((cm[(x, z)] - am[x] - bm[z] + m) ** 2 for x in la for z in lb)
    eff = None
    if na == 2 and nb == 2:
        (x0, x1), (z0, z1) = la, lb
        eff = (cm[(x1, z1)] - cm[(x1, z0)] - cm[(x0, z1)] + cm[(x0, z0)]) / 2
    return ss, eff


def _contrast(runs, f, levels):
    lo, hi = levels[f]
    return [1.0 if s[f] == hi else -1.0 for s, _ in runs]


def scan(runs, q=0.10, n_perm=999, seed="epistasis/scan"):
    runs = [(dict(s), float(y)) for s, y in runs]
    factors, levels = _check(runs)
    ys = [y for _, y in runs]
    n, m = len(ys), _mean(ys)
    mains = []
    for f in factors:
        grp = {}
        for s, y in runs:
            grp.setdefault(s[f], []).append(y)
        ss = sum(len(v) * (_mean(v) - m) ** 2 for v in grp.values())
        eff = _mean(grp[levels[f][1]]) - _mean(grp[levels[f][0]]) if len(levels[f]) == 2 else None
        mains.append({"factor": f, "levels": levels[f], "ss": ss, "df": len(levels[f]) - 1, "effect": eff})
    full = {}
    for s, y in runs:
        full.setdefault(tuple(s[f] for f in factors), []).append(y)
    pe_df = sum(len(v) - 1 for v in full.values())
    pe_ss = sum(sum((y - _mean(v)) ** 2 for y in v) for v in full.values())
    pairs = list(itertools.combinations(factors, 2))
    obs = {p: _pair_ss(runs, p[0], p[1], levels[p[0]], levels[p[1]], ys) for p in pairs}
    # aliasing among 2-level contrast columns (fractional designs)
    two = [f for f in factors if len(levels[f]) == 2]
    cols = {(f,): _contrast(runs, f, levels) for f in two}
    for a, b in itertools.combinations(two, 2):
        cols[(a, b)] = [u * v for u, v in zip(cols[(a,)], cols[(b,)])]
    alias = {}
    for key, col in cols.items():
        if len(key) != 2:
            continue
        alias[key] = [":".join(k) for k, c in cols.items() if k != key and abs(sum(u * v for u, v in zip(col, c))) == n]
    if pe_df > 0 and pe_ss > 0:
        method = f"F-test vs pure error (df {pe_df})"
        mse = pe_ss / pe_df
        pv = {p: f_sf((obs[p][0] / ((len(levels[p[0]]) - 1) * (len(levels[p[1]]) - 1))) / mse,
                      (len(levels[p[0]]) - 1) * (len(levels[p[1]]) - 1), pe_df) for p in pairs}
    else:
        method = f"permutation of additive-model residuals ({n_perm} shuffles)"
        rng = random.Random(seed)
        lm = {f: {lv: _mean([y for s, y in runs if s[f] == lv]) - m for lv in levels[f]} for f in factors}
        fit = [m + sum(lm[f][s[f]] for f in factors) for s, _ in runs]
        res = [y - fh for y, fh in zip(ys, fit)]
        exceed = {p: 0 for p in pairs}
        for _ in range(n_perm):
            rng.shuffle(res)
            yp = [fh + e for fh, e in zip(fit, res)]
            for p in pairs:
                if _pair_ss(runs, p[0], p[1], levels[p[0]], levels[p[1]], yp)[0] >= obs[p][0] - 1e-12:
                    exceed[p] += 1
        pv = {p: (exceed[p] + 1) / (n_perm + 1) for p in pairs}
    bh = benjamini_hochberg([pv[p] for p in pairs], q=q)
    ss_tot = sum((y - m) ** 2 for y in ys)
    inter = [{"pair": f"{a}:{b}", "ss": obs[(a, b)][0], "share": obs[(a, b)][0] / ss_tot if ss_tot else 0.0,
              "effect": obs[(a, b)][1], "p": pv[(a, b)], "bh": d, "aliased_with": alias.get((a, b), [])}
             for (a, b), d in zip(pairs, bh)]
    inter.sort(key=lambda r: (r["p"], -r["ss"]))
    return {"n_runs": n, "factors": factors, "method": method, "q": q, "mains": mains, "interactions": inter,
            "discoveries": [r["pair"] for r in inter if r["bh"]]}


def report(rep) -> str:
    out = [f"{rep['n_runs']} runs, {len(rep['factors'])} factors; interaction p-values by {rep['method']}",
           "main effects:"]
    for mrow in rep["mains"]:
        e = "" if mrow["effect"] is None else f"  effect {mrow['effect']:+.4g}"
        out.append(f"  {mrow['factor']:14} SS {mrow['ss']:.4g}{e}")
    out.append(f"pairwise interactions (BH at q = {rep['q']}):")
    for r in rep["interactions"]:
        e = "" if r["effect"] is None else f" effect {r['effect']:+.4g}"
        al = f"  ALIASED with {', '.join(r['aliased_with'])}" if r["aliased_with"] else ""
        out.append(f"  {'*' if r['bh'] else ' '} {r['pair']:24} SS {r['ss']:.4g} ({r['share']:.1%}){e}  p {r['p']:.3g}{al}")
    out.append(f"EPISTASIS: {', '.join(rep['discoveries']) if rep['discoveries'] else 'none survives BH'}")
    return "\n".join(out)


def _grid(rng, k, reps, inter=0.0, noise=0.5):
    names = [f"t{i}" for i in range(k)]
    runs = []
    for bits in itertools.product((0, 1), repeat=k):
        s = dict(zip(names, bits))
        mu = 1.0 * s["t0"] - 0.8 * s["t1"] + 0.6 * s["t2"] + inter * (2 * s["t1"] - 1) * (2 * s["t3"] - 1)
        runs += [(s, mu + rng.gauss(0, noise)) for _ in range(reps)]
    return runs


def _selftest() -> bool:
    rng = random.Random("epistasis-scan/selftest")
    ok = {}
    a = scan(_grid(rng, 5, 2, inter=0.6))
    ok["planted t1 x t3 interaction is the top pair and survives BH"] = (a["interactions"][0]["pair"] == "t1:t3"
                                                                        and "t1:t3" in a["discoveries"])
    ok["its 2x2 effect is recovered (planted 2 x 0.6 = 1.2)"] = abs(a["interactions"][0]["effect"] - 1.2) < 0.3
    b = scan(_grid(rng, 5, 2, inter=0.0))
    ok["additive design (replicated, F-test): no interaction survives BH"] = b["discoveries"] == []
    ok["main effects recovered (t0 +1.0, t1 -0.8)"] = (abs(b["mains"][0]["effect"] - 1.0) < 0.25
                                                       and abs(b["mains"][1]["effect"] + 0.8) < 0.25)
    c = scan(_grid(rng, 4, 1, inter=0.8, noise=0.3), n_perm=499)
    ok["unreplicated grid: permutation null still finds t1:t3"] = c["discoveries"] == ["t1:t3"] and "permutation" in c["method"]
    half = [(s, y) for s, y in _grid(rng, 4, 2, inter=0.5) if sum(s.values()) % 2 == 0]   # 2^(4-1), I = ABCD
    holed = _grid(rng, 4, 1)
    holed = [r for r in holed if not (r[0]["t0"] == 1 and r[0]["t1"] == 1)]
    try:
        scan(holed)
        ok["planted missing-cell design is rejected with a clear message"] = False
    except ValueError as e:
        ok["planted missing-cell design is rejected with a clear message"] = "no runs" in str(e)
    d = scan(half)                              # resolution IV half fraction: t0:t1 is aliased with t2:t3
    ok["2^(4-1) fraction is accepted but flags t1:t3 as aliased with t0:t2"] = any(
        r["pair"] == "t1:t3" and r["aliased_with"] == ["t0:t2"] for r in d["interactions"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    top = a["interactions"][0]
    print(f"  32-cell x2 grid: planted t1:t3 found, effect {top['effect']:+.2f} (planted +1.20), p {top['p']:.2g}; "
          f"other discoveries {len(a['discoveries']) - 1}/9 (q = 0.10 allows ~10%); additive grid discoveries "
          f"{len(b['discoveries'])}/10")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--csv" and len(argv) >= 2:
        opts = dict(zip(argv[2::2], argv[3::2]))
        yc = opts.get("--y", "y")
        with open(argv[1], newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        runs = [({k: v for k, v in r.items() if k != yc}, float(r[yc])) for r in rows]
        print(report(scan(runs, q=float(opts.get("--q", 0.10)))))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
