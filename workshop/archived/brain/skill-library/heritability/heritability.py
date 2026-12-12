"""heritability - is it the strategy or the market regime? (backs the heritability skill).

Quantitative genetics splits the variation of a trait into genotype (G), environment (E), their interaction (GxE)
and noise, and calls the genotype share "broad-sense heritability" H2 = Var(G) / Var(P) (Falconer & Mackay,
Introduction to Quantitative Genetics). Here a "genotype" is a configuration (strategy, parameter set, model) and an
"environment" is a regime, dataset or period. A balanced two-way ANOVA gives the sums of squares, F-tests and,
through the expected mean squares of the random-effects model, the variance components:

    E[MS_G]   = s2_err + r*s2_GE + r*n_e*s2_G
    E[MS_E]   = s2_err + r*s2_GE + r*n_g*s2_E
    E[MS_GE]  = s2_err + r*s2_GE
    E[MS_err] = s2_err                      (needs replicates r >= 2; with r = 1, GxE and noise are confounded)

    from heritability import decompose, f_sf
    rep = decompose([(genotype, environment, y), ...])   # balanced: every (g, e) cell, same replicate count
    rep["H2"], rep["shares"], rep["tests"], rep["verdict"], rep["best_by_env"]
    python heritability.py --csv runs.csv [--g config --e regime --y sharpe]
    python heritability.py --selftest
"""
from __future__ import annotations

import csv
import math
import random
import sys


def _betacf(a, b, x):
    """Continued fraction for the regularized incomplete beta (modified Lentz; Numerical Recipes 6.4)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1.0 - x) / b


def f_sf(f, d1, d2):
    """P(F > f) for an F(d1, d2) variable."""
    if f != f:
        return float("nan")
    if f <= 0:
        return 1.0
    return betainc(d2 / 2.0, d1 / 2.0, d2 / (d2 + d1 * f))


def _cells(rows):
    cells = {}
    for row in rows:
        if len(row) != 3:
            raise ValueError("each row must be (genotype, environment, outcome)")
        g, e, y = row
        y = float(y)
        if not math.isfinite(y):
            raise ValueError(f"non-finite outcome for ({g}, {e})")
        cells.setdefault((g, e), []).append(y)
    gs = sorted({g for g, _ in cells}, key=str)
    es = sorted({e for _, e in cells}, key=str)
    if len(gs) < 2 or len(es) < 2:
        raise ValueError("need at least 2 configurations and 2 environments")
    missing = [(g, e) for g in gs for e in es if (g, e) not in cells]
    if missing:
        raise ValueError(f"unbalanced design: {len(missing)} missing (configuration, environment) cell(s), "
                         f"e.g. {missing[0]}; run every configuration in every environment")
    counts = {len(v) for v in cells.values()}
    if len(counts) != 1:
        raise ValueError(f"unbalanced design: replicate counts differ across cells {sorted(counts)}; "
                         "use the same number of replicates everywhere (drop extras or average them)")
    return cells, gs, es, counts.pop()


def decompose(rows, alpha=0.05):
    cells, gs, es, r = _cells(rows)
    ng, ne = len(gs), len(es)
    allv = [y for v in cells.values() for y in v]
    m = sum(allv) / len(allv)
    cm = {k: sum(v) / r for k, v in cells.items()}
    gm = {g: sum(cm[(g, e)] for e in es) / ne for g in gs}
    em = {e: sum(cm[(g, e)] for g in gs) / ng for e in es}
    ss = {
        "G": r * ne * sum((gm[g] - m) ** 2 for g in gs),
        "E": r * ng * sum((em[e] - m) ** 2 for e in es),
        "GxE": r * sum((cm[(g, e)] - gm[g] - em[e] + m) ** 2 for g in gs for e in es),
        "error": sum((y - cm[k]) ** 2 for k, v in cells.items() for y in v),
    }
    ss_total = sum((y - m) ** 2 for y in allv)
    df = {"G": ng - 1, "E": ne - 1, "GxE": (ng - 1) * (ne - 1), "error": ng * ne * (r - 1)}
    ms = {k: (ss[k] / df[k] if df[k] else float("nan")) for k in ss}
    tests = {}
    if r >= 2:
        den, dden = ms["error"], df["error"]
        for k in ("G", "E", "GxE"):
            fval = ms[k] / den if den > 0 else float("inf")
            tests[k] = {"F": fval, "df": (df[k], dden), "p": f_sf(fval, df[k], dden) if den > 0 else 0.0}
        s2e = ms["error"]
        s2ge = max(0.0, (ms["GxE"] - ms["error"]) / r)
    else:
        den, dden = ms["GxE"], df["GxE"]
        for k in ("G", "E"):
            fval = ms[k] / den if den > 0 else float("inf")
            tests[k] = {"F": fval, "df": (df[k], dden), "p": f_sf(fval, df[k], dden) if den > 0 else 0.0}
        tests["GxE"] = {"F": None, "df": None, "p": None,
                        "note": "no replicates: GxE cannot be separated from noise (add replicates)"}
        s2e, s2ge = ms["GxE"], 0.0
    comp = {"G": max(0.0, (ms["G"] - ms["GxE"]) / (r * ne)),
            "E": max(0.0, (ms["E"] - ms["GxE"]) / (r * ng)),
            "GxE": s2ge, "error": s2e}
    tot = sum(comp.values())
    shares = {k: (v / tot if tot > 0 else 0.0) for k, v in comp.items()}
    best = {e: max(gs, key=lambda g: cm[(g, e)]) for e in es}
    sig = {k: (t["p"] is not None and t["p"] < alpha) for k, t in tests.items()}
    lead = max(("G", "E", "GxE"), key=lambda k: shares[k])
    if not any(sig.values()) or shares[lead] < 0.2:
        verdict = "mostly noise - neither the strategy nor the regime explains much"
    elif lead == "G":
        verdict = "mostly the strategy"
    elif lead == "E":
        verdict = "mostly the market regime"
    else:
        verdict = "it depends on the regime (strong GxE)"
    notes = []
    if lead == "G" and sig.get("GxE") and shares["GxE"] >= 0.5 * shares["G"]:
        notes.append("strong GxE too: the configuration ranking shifts across environments")
    if len(set(best.values())) > 1:
        notes.append(f"the best configuration differs across environments ({len(set(best.values()))} distinct winners)")
    if r == 1:
        notes.append("r = 1: the GxE share is folded into 'error'; add replicates to separate them")
    return {"n_g": ng, "n_e": ne, "r": r, "grand_mean": m, "ss": ss, "ss_total": ss_total, "df": df, "ms": ms,
            "tests": tests, "components": comp, "shares": shares, "H2": shares["G"], "gxe_share": shares["GxE"],
            "verdict": verdict, "notes": notes, "best_by_env": best}


def report(rep) -> str:
    out = [f"{rep['n_g']} configurations x {rep['n_e']} environments x {rep['r']} replicate(s)",
           "source   SS          df    F        p        variance share"]
    for k in ("G", "E", "GxE", "error"):
        t = rep["tests"].get(k, {})
        f = "" if not t or t.get("F") is None else f"{t['F']:.3g}"
        p = "" if not t or t.get("p") is None else f"{t['p']:.3g}"
        out.append(f"{k:8} {rep['ss'][k]:<11.4g} {rep['df'][k]:<5} {f:8} {p:8} {rep['shares'][k]:.1%}")
    out.append(f"H2 (configuration share) = {rep['H2']:.1%}   GxE share = {rep['gxe_share']:.1%}")
    out.append(f"VERDICT: {rep['verdict']}")
    out += ["  note: " + n for n in rep["notes"]]
    return "\n".join(out)


def _design(rng, ng, ne, r, kind, size=2.0, noise=0.3):
    ge = [[rng.gauss(0, size) for _ in range(ne)] for _ in range(ng)]
    rm = [sum(row) / ne for row in ge]
    cmn = [sum(ge[i][j] for i in range(ng)) / ng for j in range(ne)]
    gr = sum(rm) / ng
    ge = [[ge[i][j] - rm[i] - cmn[j] + gr for j in range(ne)] for i in range(ng)]   # double-centred: pure GxE
    gfx = [rng.gauss(0, size) for _ in range(ng)]
    efx = [rng.gauss(0, size) for _ in range(ne)]
    rows = []
    for i in range(ng):
        for j in range(ne):
            mu = {"G": gfx[i], "E": efx[j], "GxE": ge[i][j], "none": 0.0}[kind]
            rows += [(f"cfg{i}", f"env{j}", mu + rng.gauss(0, noise)) for _ in range(r)]
    return rows


def _selftest() -> bool:
    rng = random.Random("heritability/selftest")
    ok = {}
    ok["F tail: F(1,10) at 4.965 is p = 0.05"] = abs(f_sf(4.965, 1, 10) - 0.05) < 1e-3
    ok["F tail: F(5,20) at 2.711 is p = 0.05"] = abs(f_sf(2.711, 5, 20) - 0.05) < 1e-3
    pg = decompose(_design(rng, 6, 4, 3, "G"))
    pe = decompose(_design(rng, 6, 4, 3, "E"))
    px = decompose(_design(rng, 6, 4, 3, "GxE"))
    pn = decompose(_design(rng, 6, 4, 3, "none"))
    ok["planted pure-G -> 'mostly the strategy', H2 > 0.8"] = pg["verdict"] == "mostly the strategy" and pg["H2"] > 0.8
    ok["planted pure-E -> 'mostly the market regime', H2 < 0.05"] = (pe["verdict"] == "mostly the market regime"
                                                                    and pe["H2"] < 0.05)
    ok["planted pure-GxE -> 'it depends on the regime', GxE share > 0.8"] = (px["verdict"].startswith("it depends")
                                                                           and px["gxe_share"] > 0.8)
    ok["pure noise -> 'mostly noise'"] = pn["verdict"].startswith("mostly noise")
    ok["sums of squares add up to the total"] = all(abs(sum(d["ss"].values()) - d["ss_total"]) < 1e-9 * (1 + d["ss_total"])
                                                    for d in (pg, pe, px, pn))
    bad = _design(rng, 3, 3, 2, "G")[:-1]
    try:
        decompose(bad)
        ok["planted unbalanced design (one replicate missing) is rejected"] = False
    except ValueError:
        ok["planted unbalanced design (one replicate missing) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  H2: pure-G {pg['H2']:.1%}, pure-E {pe['H2']:.1%}, pure-GxE {px['H2']:.1%} (GxE share "
          f"{px['gxe_share']:.1%}), noise {pn['H2']:.1%}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--csv" and len(argv) >= 2:
        opts = dict(zip(argv[2::2], argv[3::2]))
        gc, ec, yc = opts.get("--g", "genotype"), opts.get("--e", "environment"), opts.get("--y", "y")
        with open(argv[1], newline="", encoding="utf-8") as fh:
            rows = [(d[gc], d[ec], d[yc]) for d in csv.DictReader(fh)]
        print(report(decompose(rows)))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
