"""mcs - Hansen, Lunde & Nason (2011) Model Confidence Set from a loss matrix (stdlib only).

Given losses L[i][t] for m models over T periods (lower = better), return the set of models that are NOT
significantly worse than the best at level alpha, with an MCS p-value per model. Elimination rule T_max:
  d_i = Lbar_i - mean_{j in M} Lbar_j ; t_i = d_i / se_i ; T = max_i t_i
  se_i and the null distribution of T come from ONE set of circular moving-block bootstrap draws (shared
  across models, so cross-model correlation and autocorrelation are kept). p = share of T*_b >= T.
  If p < alpha the model with the largest t_i is dropped and the test repeats on the survivors.
MCS p-value of the k-th eliminated model = max of the elimination-test p-values up to step k; the last
survivor gets 1.0. The MCS at level alpha = {i : p_MCS_i >= alpha}.

    from mcs import mcs
    res = mcs({"a": [...], "b": [...]}, alpha=0.10, B=1000, block=5, seed=1)
    python mcs.py losses.csv [--alpha 0.10] [--B 1000] [--block 5] [--seed 1] [--drop-cols date]
    python mcs.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import sys
from pathlib import Path


def _block_indices(T: int, block: int, rng: random.Random) -> list[int]:
    """Circular moving-block resample of 0..T-1: blocks of `block` consecutive periods, wrapping, cut to T."""
    out: list[int] = []
    while len(out) < T:
        s = rng.randrange(T)
        out.extend((s + k) % T for k in range(block))
    return out[:T]


def mcs_pvalues(p_tests: list) -> list:
    """MCS p-value of the k-th eliminated model = max of the elimination-test p-values up to step k."""
    out, running = [], 0.0
    for p in p_tests:
        running = max(running, p)
        out.append(running)
    return out


def mcs(losses: dict, alpha: float = 0.10, B: int = 1000, block: int | None = None, seed: int = 1) -> dict:
    names = list(losses)
    m = len(names)
    if m < 2:
        raise ValueError("need at least 2 models")
    L = [list(map(float, losses[n])) for n in names]
    T = len(L[0])
    if any(len(r) != T for r in L):
        raise ValueError("all models need the same number of periods")
    if T < 10:
        raise ValueError("need at least 10 periods")
    block = block or max(1, round(T ** (1 / 3)))
    rng = random.Random(seed)
    Lbar = [sum(r) / T for r in L]
    boot = []                                   # boot[b][i] = bootstrap mean loss of model i
    for _ in range(B):
        idx = _block_indices(T, block, rng)
        boot.append([sum(r[t] for t in idx) / T for r in L])
    alive = list(range(m))
    pval: dict[int, float] = {}
    steps = []
    running = 0.0
    while len(alive) > 1:
        k = len(alive)
        mu = sum(Lbar[i] for i in alive) / k
        d = {i: Lbar[i] - mu for i in alive}
        dstar = []
        for bm in boot:
            mub = sum(bm[i] for i in alive) / k
            dstar.append({i: bm[i] - mub for i in alive})
        se = {i: math.sqrt(sum((ds[i] - d[i]) ** 2 for ds in dstar) / B) for i in alive}
        tstat = {}
        for i in alive:
            if se[i] > 0:
                tstat[i] = d[i] / se[i]
            else:
                tstat[i] = 0.0 if abs(d[i]) < 1e-15 else math.copysign(math.inf, d[i])
        Tmax = max(tstat.values())
        exceed = 0
        for ds in dstar:
            tb = max(((ds[i] - d[i]) / se[i]) if se[i] > 0 else 0.0 for i in alive)
            exceed += tb >= Tmax
        p = exceed / B
        worst = max(alive, key=lambda i: tstat[i])
        running = mcs_pvalues([running, p])[-1]
        pval[worst] = running
        steps.append({"dropped": names[worst], "t": tstat[worst], "p_test": p, "p_mcs": running, "k": k})
        alive.remove(worst)
    pval[alive[0]] = 1.0
    rows = [{"model": names[i], "mean_loss": Lbar[i], "p_mcs": pval[i], "in_mcs": pval[i] >= alpha}
            for i in sorted(range(m), key=lambda i: -pval[i])]
    return {"alpha": alpha, "B": B, "block": block, "T": T, "rows": rows, "steps": steps,
            "mcs": [r["model"] for r in rows if r["in_mcs"]]}


def read_losses(path: str, drop_cols=()) -> dict:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"{path}: no rows")
    cols = [c for c in rows[0] if c not in drop_cols]
    out = {}
    for c in cols:
        try:
            out[c] = [float(r[c]) for r in rows]
        except (TypeError, ValueError):
            raise ValueError(f"column {c!r} is not numeric everywhere - pass it in --drop-cols") from None
    return out


def render(res: dict) -> str:
    out = [f"MCS (T_max, circular block bootstrap B={res['B']} block={res['block']}, T={res['T']}, alpha={res['alpha']})",
           f"{'model':<20} {'mean_loss':>12} {'p_mcs':>7}  in MCS"]
    for r in res["rows"]:
        out.append(f"{r['model']:<20} {r['mean_loss']:>12.6g} {r['p_mcs']:>7.3f}  {'YES' if r['in_mcs'] else 'no'}")
    out.append("elimination order: " + ", ".join(f"{s['dropped']} (p {s['p_test']:.3f})" for s in res["steps"]))
    out.append(f"MCS = {{{', '.join(res['mcs'])}}}  ({len(res['mcs'])} of {len(res['rows'])} models)")
    return "\n".join(out)


def _world(rng: random.Random, T: int, shifts: dict, phi: float = 0.4) -> dict:
    """Losses = shared AR(1) market component + own noise + planted mean shift per model."""
    c, common = 0.0, []
    for _ in range(T):
        c = phi * c + rng.gauss(0, 1)
        common.append(c)
    return {n: [1.0 + common[t] + rng.gauss(0, 0.5) + s for t in range(T)] for n, s in shifts.items()}


def _selftest() -> int:
    results = []

    def check(ok, what):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + what)

    rng = random.Random(7)
    w = _world(rng, 400, {"best": 0.0, "twin": 0.0, "worse": 0.25, "awful": 1.0})
    r = mcs(w, alpha=0.10, B=400, seed=3)
    check("best" in r["mcs"] and "twin" in r["mcs"], f"truly-best and its tied twin kept: MCS={r['mcs']}")
    check("awful" not in r["mcs"] and "worse" not in r["mcs"], "clearly worse models (+0.25, +1.0) dropped")
    check(r["steps"][0]["dropped"] == "awful", "the worst model is eliminated first")
    ps = [s["p_mcs"] for s in r["steps"]]
    check(ps == sorted(ps), "MCS p-values are non-decreasing along the elimination order")
    check(mcs_pvalues([0.0, 0.3, 0.1, 0.5]) == [0.0, 0.3, 0.3, 0.5],
          "a later smaller test p cannot lower an MCS p-value (running max)")
    # size: all models equal -> the full set should be kept about (1-alpha) of the time
    lost = 0
    for s in range(30):
        w0 = _world(random.Random(100 + s), 200, {"a": 0.0, "b": 0.0, "c": 0.0})
        lost += len(mcs(w0, alpha=0.10, B=200, seed=s)["mcs"]) < 3
    check(lost / 30 <= 0.25, f"equal models: full set dropped a model in {lost}/30 worlds (nominal ~0.10)")
    # input guards
    try:
        mcs({"a": [1.0] * 20, "b": [1.0] * 19})
        check(False, "ragged loss matrix refused")
    except ValueError:
        check(True, "ragged loss matrix refused")
    # CSV round trip
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "l.csv"
        with open(p, "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f)
            wr.writerow(["date", "best", "awful"])
            for t in range(60):
                wr.writerow([f"d{t}", w["best"][t], w["awful"][t]])
        got = read_losses(str(p), drop_cols=("date",))
        check(list(got) == ["best", "awful"] and len(got["best"]) == 60, "CSV reader keeps model columns, drops date")
    n_ok = sum(results)
    print(f"{n_ok}/{len(results)} passed")
    return 0 if all(results) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--alpha", type=float, default=0.10)
    ap.add_argument("--B", type=int, default=1000)
    ap.add_argument("--block", type=int)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--drop-cols", default="")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.csv:
        ap.error("give a losses CSV (columns = models, rows = periods) or --selftest")
    drop = tuple(c for c in a.drop_cols.split(",") if c)
    print(render(mcs(read_losses(a.csv, drop), a.alpha, a.B, a.block, a.seed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
