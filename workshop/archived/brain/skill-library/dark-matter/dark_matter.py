"""dark_matter - infer the factor a model is MISSING from what it cannot explain (backs the dark-matter skill).

Astronomy: Zwicky (1933, Coma cluster) and Rubin & Ford (1970, galaxy rotation curves) inferred unseen mass from
the RESIDUAL motion that visible matter could not explain. Here the "visible matter" is your model, and the
residual motion is its residual panel (assets x time). If the residuals of different assets move TOGETHER, there
is a common factor the model does not have.

Method: principal components of the residual correlation matrix (matrix_lite.eigh), each eigenvalue compared
with two noise baselines:
  * Marchenko-Pastur upper edge for N series x T observations of iid unit-variance noise:
        lambda_plus = (1 + sqrt(N/T))^2        (from memory - verify; Marchenko & Pastur 1967;
                                                 Laloux et al. 1999 for its use on return correlations)
  * a column-permutation null: shuffle each asset's residuals independently in time (kills co-movement, keeps
    each asset's distribution) and take the 95th percentile of the k-th eigenvalue.
A factor counts only if its eigenvalue beats BOTH. Loadings = eigenvector; factor series = projection.

    from dark_matter import residual_factors
    r = residual_factors(panel, names=None, perms=30)     # panel: list of rows, one row per asset
    python dark_matter.py residuals.csv [--perms 30]       # CSV: one row per asset, first column = name
    python dark_matter.py --selftest
"""
from __future__ import annotations

import csv
import math
import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "matrix-lite"))
from matrix_lite import eigh  # noqa: E402


def _standardize(panel):
    if not panel or len(panel) < 2:
        raise ValueError("need at least 2 assets (rows)")
    T = len(panel[0])
    if any(len(r) != T for r in panel):
        raise ValueError("ragged panel: every asset row must have the same length")
    if T < 10:
        raise ValueError("need at least 10 time points")
    out = []
    for i, r in enumerate(panel):
        r = [float(v) for v in r]
        if any(not math.isfinite(v) for v in r):
            raise ValueError(f"non-finite residual in row {i}")
        mu = sum(r) / T
        sd = math.sqrt(sum((v - mu) ** 2 for v in r) / T)
        if sd <= 1e-12:
            raise ValueError(f"row {i} is constant (zero-variance residual)")
        out.append([(v - mu) / sd for v in r])
    return out


def _corr(z):
    T = len(z[0])
    n = len(z)
    c = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i, n):
            c[i][j] = c[j][i] = sum(a * b for a, b in zip(z[i], z[j])) / T
    return c


def mp_edge(n, t):
    """Marchenko-Pastur upper edge for an n x n correlation matrix from t iid observations (from memory - verify)."""
    return (1.0 + math.sqrt(n / t)) ** 2


def residual_factors(panel, names=None, perms=30, seed="dark_matter", top=None):
    """PCA of the residual correlation matrix with Marchenko-Pastur and permutation baselines."""
    z = _standardize(panel)
    n, T = len(z), len(z[0])
    if n > 80:
        raise ValueError("more than 80 assets - pure-Python eigh is too slow; use numpy")
    names = names or [f"a{i}" for i in range(n)]
    w, V = eigh(_corr(z))
    edge = mp_edge(n, T)
    rng = random.Random(seed)
    null = [[] for _ in range(n)]
    for _ in range(int(perms)):
        zp = []
        for r in z:
            r = r[:]
            rng.shuffle(r)
            zp.append(r)
        wp, _ = eigh(_corr(zp))
        for k, v in enumerate(wp):
            null[k].append(v)
    q95 = [sorted(v)[int(0.95 * (len(v) - 1))] if v else None for v in null]
    factors = []
    for k in range(n if top is None else min(top, n)):
        beats_mp = w[k] > edge
        beats_perm = q95[k] is None or w[k] > q95[k]
        load = [V[i][k] for i in range(n)]
        if sum(load) < 0:                                  # sign convention: loadings sum positive
            load = [-x for x in load]
        series = [sum(load[i] * z[i][t] for i in range(n)) for t in range(T)]
        factors.append({"k": k + 1, "eigenvalue": w[k], "var_explained": w[k] / n, "mp_edge": edge,
                        "perm95": q95[k], "significant": beats_mp and beats_perm,
                        "loadings": dict(zip(names, load)), "series": series})
    n_sig = 0
    for f in factors:
        if not f["significant"]:
            break
        n_sig += 1
    verdict = "MISSING FACTOR(S)" if n_sig else "NO COMMON FACTOR"
    return {"n_assets": n, "T": T, "n_significant": n_sig, "verdict": verdict, "mp_edge": edge,
            "factors": factors, "perms": int(perms)}


def _pearson(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) or 1e-300
    return num / den


def _selftest() -> bool:
    ok = {}
    rng = random.Random("dark_matter/selftest")
    N, T = 12, 200
    f = [rng.gauss(0, 1) for _ in range(T)]
    beta = [rng.uniform(0.3, 0.9) for _ in range(N)]
    panel = [[beta[i] * f[t] + rng.gauss(0, 1) for t in range(T)] for i in range(N)]
    r = residual_factors(panel, perms=20)
    ok["planted missing factor: exactly 1 significant residual factor"] = r["n_significant"] == 1
    top = r["factors"][0]
    ok["loadings track the planted betas (corr > 0.9)"] = _pearson(list(top["loadings"].values()), beta) > 0.9
    # ceiling here is ~sqrt(sum b^2 / (1 + sum b^2)) ~ 0.90 for these betas, so 0.8 tests recovery, not luck
    ok["factor series tracks the planted factor (|corr| > 0.8)"] = abs(_pearson(top["series"], f)) > 0.8
    noise = [[rng.gauss(0, 1) for _ in range(T)] for _ in range(N)]
    rn = residual_factors(noise, perms=20)
    ok["pure noise: no significant factor"] = rn["n_significant"] == 0
    ok["noise top eigenvalue sits near the Marchenko-Pastur edge (within 25%)"] = (
        abs(rn["factors"][0]["eigenvalue"] / rn["mp_edge"] - 1) < 0.25)
    g = [rng.gauss(0, 1) for _ in range(T)]
    gam = [(0.8 if i % 2 else -0.8) for i in range(N)]
    two = [[beta[i] * f[t] + gam[i] * g[t] + rng.gauss(0, 1) for t in range(T)] for i in range(N)]
    ok["two planted factors: 2 significant"] = residual_factors(two, perms=20)["n_significant"] == 2
    try:
        residual_factors([[1.0] * T] + panel[1:], perms=0)
        ok["planted bad input (constant residual row) is rejected"] = False
    except ValueError:
        ok["planted bad input (constant residual row) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    perms = int(argv[argv.index("--perms") + 1]) if "--perms" in argv else 30
    names, panel = [], []
    with open(argv[0], newline="", encoding="utf-8") as fh:
        for row in csv.reader(fh):
            try:
                vals = [float(x) for x in row[1:] if x.strip() != ""]
            except ValueError:
                continue
            names.append(row[0])
            panel.append(vals)
    r = residual_factors(panel, names, perms=perms, top=5)
    print(f"{r['n_assets']} assets x {r['T']} obs   MP edge {r['mp_edge']:.3f}   verdict: {r['verdict']} "
          f"({r['n_significant']})")
    for fct in r["factors"]:
        p = "-" if fct["perm95"] is None else f"{fct['perm95']:.3f}"
        lead = sorted(fct["loadings"].items(), key=lambda kv: -abs(kv[1]))[:5]
        print(f"  PC{fct['k']}: eig {fct['eigenvalue']:.3f} ({100 * fct['var_explained']:.1f}%)  perm95 {p}  "
              f"{'SIGNIFICANT' if fct['significant'] else 'noise'}   top loadings "
              + ", ".join(f"{a}={b:+.2f}" for a, b in lead))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
