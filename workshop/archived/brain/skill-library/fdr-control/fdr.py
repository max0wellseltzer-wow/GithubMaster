"""fdr - test many signals at once without drowning in false positives (backs the fdr-control skill).

Run 200 signal tests at p < 0.05 and about 10 "discoveries" are pure luck. Two ways to correct:
  * FWER (family-wise error: chance of ANY false positive): bonferroni, holm. Strict; low power with many tests.
  * FDR (false discovery rate: expected SHARE of discoveries that are false): benjamini_hochberg (independent or
    positively dependent tests), benjamini_yekutieli (any dependence, more conservative), storey_qvalues
    (estimates the share of true nulls pi0 and gains power when many signals are real).

    from fdr import bonferroni, holm, benjamini_hochberg, benjamini_yekutieli, storey_qvalues
    benjamini_hochberg(pvals, q=0.10)    # -> list of bools (rejected = "discovery"), same order as pvals
    storey_qvalues(pvals)                # -> {qvalues, pi0}; discovery when q-value <= your FDR level
    python fdr.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from statistics import NormalDist


def _check(p):
    if not p:
        raise ValueError("need at least one p-value")
    if any(not (0 <= v <= 1) or v != v for v in p):
        raise ValueError("p-values must be in [0, 1]")


def bonferroni(p, alpha=0.05):
    _check(p)
    return [v <= alpha / len(p) for v in p]


def holm(p, alpha=0.05):
    _check(p)
    m, order, out = len(p), sorted(range(len(p)), key=lambda i: p[i]), [False] * len(p)
    for rank, i in enumerate(order):
        if p[i] > alpha / (m - rank):
            break
        out[i] = True
    return out


def _step_up(p, q, c=1.0):
    _check(p)
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    k = 0
    for rank, i in enumerate(order, start=1):
        if p[i] <= rank / m * q / c:
            k = rank
    out = [False] * m
    for i in order[:k]:
        out[i] = True
    return out


def benjamini_hochberg(p, q=0.10):
    return _step_up(p, q)


def benjamini_yekutieli(p, q=0.10):
    return _step_up(p, q, c=sum(1 / i for i in range(1, len(p) + 1)))


def storey_qvalues(p, lam=0.5):
    """q-values (Storey 2002) with pi0 = #{p > lam} / ((1 - lam) m), capped at 1."""
    _check(p)
    m = len(p)
    pi0 = min(1.0, sum(v > lam for v in p) / ((1 - lam) * m)) or 1.0 / m
    order = sorted(range(m), key=lambda i: p[i])
    q, running = [0.0] * m, 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        running = min(running, pi0 * m * p[i] / rank)
        q[i] = min(running, 1.0)
    return {"qvalues": q, "pi0": pi0}


def _sim(rng, m_null=900, m_sig=100, effect=3.0):
    nd = NormalDist()
    p = [1 - nd.cdf(rng.gauss(0, 1)) for _ in range(m_null)] + [1 - nd.cdf(rng.gauss(effect, 1)) for _ in range(m_sig)]
    return p, [False] * m_null + [True] * m_sig


def _selftest() -> bool:
    ok = {}
    rng = random.Random("fdr/selftest")
    fdp, pw_bh, pw_bon, pw_holm, pw_st, by_sub, holm_sup, pi0s, q_match = [], [], [], [], [], True, True, [], True
    for _ in range(150):
        p, truth = _sim(rng)
        bh, bon, hm, by = benjamini_hochberg(p, 0.10), bonferroni(p), holm(p), benjamini_yekutieli(p, 0.10)
        st = storey_qvalues(p)
        disc = sum(bh)
        fdp.append(sum(r and not t for r, t in zip(bh, truth)) / disc if disc else 0.0)
        pw_bh.append(sum(r and t for r, t in zip(bh, truth)) / 100)
        pw_bon.append(sum(r and t for r, t in zip(bon, truth)) / 100)
        pw_holm.append(sum(r and t for r, t in zip(hm, truth)) / 100)
        pw_st.append(sum(qq <= 0.10 and t for qq, t in zip(st["qvalues"], truth)) / 100)
        by_sub &= all(b <= a for a, b in zip(bh, by))
        holm_sup &= all(h >= b for b, h in zip(bon, hm))
        pi0s.append(st["pi0"])
        q_bh = storey_qvalues(p, lam=0.0)                         # pi0 = 1 -> q-values reproduce BH exactly
        q_match &= [v <= 0.10 for v in q_bh["qvalues"]] == bh
    mfdp = sum(fdp) / len(fdp)
    ok["BH keeps the realised false discovery share under q = 10%"] = mfdp <= 0.10
    ok["BH finds far more real signals than Bonferroni"] = sum(pw_bh) > 1.5 * sum(pw_bon)
    ok["Holm rejects everything Bonferroni does (never less)"] = holm_sup and sum(pw_holm) >= sum(pw_bon)
    hand = [0.01, 0.04, 0.03, 0.005]          # sorted .005<=.05/4 yes, .01<=.05/3 yes, .03<=.05/2 no -> stop
    ok["Holm on a hand-worked case stops at the first failure"] = holm(hand) == [True, False, False, True]
    # BY threshold k*q/(m*H_m): with m=4, H_4=2.0833, q=0.05 -> rank 2 threshold 0.0120, so p=0.0115 passes
    # (with H_5 it would be 0.0109 and fail) - pins the harmonic constant the mutation audit found unpinned
    ok["BY on a hand-worked case uses exactly H_m"] = benjamini_yekutieli([0.005, 0.0115, 0.5, 0.9], q=0.05) == [True, True, False, False]
    ok["Storey pi0 hand-worked: 2 of 6 above 0.5 -> 2/(0.5*6) = 2/3"] = abs(
        storey_qvalues([0.01, 0.02, 0.6, 0.2, 0.3, 0.9])["pi0"] - 2 / 3) < 1e-12
    ok["Storey pi0 is capped at 1 (all p above lambda)"] = storey_qvalues([0.6, 0.7, 0.8, 0.9, 0.95, 0.99])["pi0"] == 1.0
    ok["q-value of the smallest p is computed (hand-worked 0.02)"] = abs(storey_qvalues(hand, lam=0.0)["qvalues"][3] - 0.02) < 1e-12
    ok["BY (any dependence) is never looser than BH"] = by_sub
    ok["Storey pi0 estimates the 90% share of true nulls (0.85-0.95)"] = 0.85 <= sum(pi0s) / len(pi0s) <= 0.95
    ok["q-values with pi0 = 1 give exactly the BH decisions"] = q_match
    allnull = [rng.random() for _ in range(1000)]
    ok["1000 pure-noise tests: raw p < 0.05 'finds' ~50, BH finds ~0"] = (sum(v < 0.05 for v in allnull) > 30
                                                                         and sum(benjamini_hochberg(allnull)) <= 2)
    try:
        benjamini_hochberg([0.01, 1.3])
        ok["planted bad input (p-value > 1) is rejected"] = False
    except ValueError:
        ok["planted bad input (p-value > 1) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    n = len(pw_bh)
    print(f"  900 nulls + 100 real signals, 150 sims: BH FDR {mfdp:.3f} (target 0.10); power BH {sum(pw_bh) / n:.2f}, "
          f"Storey {sum(pw_st) / n:.2f}, Holm {sum(pw_holm) / n:.2f}, Bonferroni {sum(pw_bon) / n:.2f}; "
          f"pi0 {sum(pi0s) / len(pi0s):.3f}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
