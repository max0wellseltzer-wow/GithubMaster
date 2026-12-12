"""eigen - Eigen's error threshold: formula, quasispecies simulation, and a rewrite-chain estimator
(backs the error-threshold skill).

Seed: mutation x prompt hybrids of hybrids. Eigen 1971 ("Selforganization of matter and the evolution of
biological macromolecules", Naturwissenschaften 58): a master sequence of length L with replication advantage
sigma over its mutants, copied with per-site error rate mu, keeps a foothold only while sigma * (1-mu)^L > 1.
The critical rate is mu_c = 1 - sigma^(-1/L) ~ ln(sigma)/L for small mu. Above it the population melts into a
cloud of mutants: the information is lost, however good the master was. Without back mutation the master's
equilibrium frequency is x0 = (sigma Q - 1)/(sigma - 1), Q = (1-mu)^L.
(From memory - verify against Eigen 1971 and Nowak, "Evolutionary Dynamics" 2006, ch. 3.)

(a) critical_rate(sigma, L); quasispecies(sigma, L, mu) - the deterministic quasispecies equation on the sharp-
    peak landscape, reduced exactly to Hamming classes 0..L (back mutation included).
(b) chain_retention(original, hops) - for successive rewrites of a text (paraphrase hops, summaries of summaries,
    lossy transforms), per-hop retention of the original's key tokens, the mean per-hop fidelity Q, the number of
    hops until retention falls below `floor`, and the Eigen view: with per-key loss u = 1 - Q, a chain whose
    every hop re-checks against a reference with advantage sigma can hold at most ln(sigma)/u keys.

    python eigen.py --selftest
    python eigen.py chain ORIGINAL HOP1 HOP2 ...   (text files)
"""
from __future__ import annotations

import math
import random
import re
import sys
from pathlib import Path

STOP = set("""a an and are as at be been but by for from has have he her his i if in into is it its of on or
our she so than that the their them then there these they this to was we were what when which who will with
you your not no can could would should may might must also just only very more most such each other about over
under after before while because""".split())


# ------------------------------------------------------------------ (a) the threshold
def critical_rate(sigma: float, L: int) -> dict:
    if sigma <= 1.0 or L < 1:
        raise ValueError("need sigma > 1 (the master must have an advantage) and L >= 1")
    exact = 1.0 - sigma ** (-1.0 / L)
    return {"exact": exact, "approx": math.log(sigma) / L, "sigma": sigma, "L": L}


def _binom_row(n, p):
    """P(k successes of n) for k = 0..n."""
    if p <= 0:
        return [1.0] + [0.0] * n
    if p >= 1:
        return [0.0] * n + [1.0]
    lp, lq = math.log(p), math.log1p(-p)
    return [math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * lp + (n - k) * lq)
            for k in range(n + 1)]


def _class_mutation(L, mu):
    """M[k][j] = P(a class-k sequence's copy is in class j): a of its k errors revert, b of L-k correct sites err."""
    M = []
    for k in range(L + 1):
        rev, new = _binom_row(k, mu), _binom_row(L - k, mu)
        row = [0.0] * (L + 1)
        for a, pa in enumerate(rev):
            if pa < 1e-300:
                continue
            for b, pb in enumerate(new):
                row[k - a + b] += pa * pb
        M.append(row)
    return M


def quasispecies(sigma: float, L: int, mu: float, iters: int = 600, tol: float = 1e-12) -> dict:
    """Iterate x' = (fitness-weighted x) through the mutation matrix, normalised; start from the pure master."""
    if sigma <= 1.0 or L < 1 or not 0.0 <= mu < 1.0:
        raise ValueError("need sigma > 1, L >= 1, 0 <= mu < 1")
    M = _class_mutation(L, mu)
    x = [1.0] + [0.0] * L
    for _ in range(iters):
        w = [x[0] * sigma] + x[1:]
        tot = sum(w)
        nxt = [0.0] * (L + 1)
        for k, wk in enumerate(w):
            if wk:
                row = M[k]
                for j in range(L + 1):
                    nxt[j] += wk * row[j]
        nxt = [v / tot for v in nxt]
        if abs(nxt[0] - x[0]) < tol:
            x = nxt
            break
        x = nxt
    Q = (1.0 - mu) ** L
    return {"mu": mu, "master": x[0], "classes": x, "no_back_mutation_x0": max(0.0, (sigma * Q - 1) / (sigma - 1)),
            "random_baseline": 0.5 ** L}


def find_transition(sigma, L, level=0.01, lo=0.0, hi=None, rounds=14) -> float:
    """Bisection for the rate where the simulated master frequency crosses `level`."""
    hi = hi if hi is not None else min(0.5, 4 * math.log(sigma) / L)
    for _ in range(rounds):
        mid = (lo + hi) / 2
        if quasispecies(sigma, L, mid)["master"] > level:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ------------------------------------------------------------------ (b) rewrite chains
def _tokens(text):
    """Lower-case words and numbers; inner '.', '%', '-' kept (3.5%, walk-forward), trailing punctuation dropped."""
    return {t.rstrip("._-") for t in re.findall(r"[a-z0-9][a-z0-9_.%-]*", text.lower())}


def key_tokens(text, keys=None, min_len=4):
    if keys is not None:
        return {k.lower() for k in keys}
    return {t for t in _tokens(text) if (len(t) >= min_len or any(c.isdigit() for c in t)) and t not in STOP}


def chain_retention(original: str, hops, keys=None, floor: float = 0.5, sigma: float = 2.0) -> dict:
    """hops: the successive rewrites [hop1, hop2, ...]. Retention R_h = share of the original's key tokens still
    present in hop h. Q = R_last ** (1/H) (geometric mean per-hop fidelity). safe_hops = hops until R < floor
    under constant Q (None when Q == 1: nothing lost). Eigen view: per-key loss u = 1 - Q; a chain that re-checks
    against a reference with advantage sigma keeps its key set only while len(keys) < ln(sigma)/u."""
    hops = list(hops)
    K = key_tokens(original, keys)
    if not K or not hops:
        raise ValueError("need an original with key tokens and at least one hop")
    if not 0.0 < floor < 1.0 or sigma <= 1.0:
        raise ValueError("need 0 < floor < 1 and sigma > 1")
    ret = []
    for h in hops:
        toks = _tokens(h)
        ret.append(sum(1 for k in K if k in toks) / len(K))
    per_hop = [ret[0]] + [(b / a if a else 0.0) for a, b in zip(ret, ret[1:])]
    Q = ret[-1] ** (1.0 / len(ret)) if ret[-1] > 0 else 0.0
    if Q >= 1.0:
        safe, max_keys = None, math.inf
    elif Q <= 0.0:
        safe, max_keys = 0, 0.0
    else:
        safe = int(math.floor(math.log(floor) / math.log(Q)))
        max_keys = math.log(sigma) / (1.0 - Q)
    already = next((i + 1 for i, r in enumerate(ret) if r < floor), None)
    return {"keys": len(K), "retention": ret, "per_hop": per_hop, "Q": Q, "safe_hops": safe,
            "lost_at_hop": already, "max_keys_with_refresh": max_keys,
            "over_threshold": len(K) > max_keys,
            "verdict": ("lossless - no information lost along the chain" if safe is None else
                        f"~{safe} hops before retention drops below {floor:.0%} (per-hop fidelity {Q:.3f})")}


def _selftest() -> bool:
    ok = {}
    rng = random.Random("eigen/selftest")
    sigma, L = 10.0, 50
    cr = critical_rate(sigma, L)
    ok["formula: mu_c = 1 - sigma^(-1/L) agrees with ln(sigma)/L in the small-mu limit (within 5%)"] = (
        abs(cr["exact"] - cr["approx"]) / cr["approx"] < 0.05)
    below, above = quasispecies(sigma, L, 0.5 * cr["exact"]), quasispecies(sigma, L, 1.5 * cr["exact"])
    print(f"  sigma={sigma:g}, L={L}: mu_c = {cr['exact']:.4f} (ln(sigma)/L = {cr['approx']:.4f}); master at "
          f"0.5 mu_c = {below['master']:.3f} (no-back-mutation formula {below['no_back_mutation_x0']:.3f}), "
          f"at 1.5 mu_c = {above['master']:.2e}")
    ok["simulation: master persists below the threshold and is lost above it"] = (
        below["master"] > 0.1 and above["master"] < 1e-3)
    ok["simulation matches x0 = (sigma Q - 1)/(sigma - 1) below the threshold (within 0.02)"] = (
        abs(below["master"] - below["no_back_mutation_x0"]) < 0.02)
    t = find_transition(sigma, L)
    print(f"  simulated transition (master < 1%) at mu = {t:.4f}, ln(sigma)/L = {cr['approx']:.4f}")
    ok["simulated transition lands within 15% of ln(sigma)/L"] = abs(t - cr["approx"]) / cr["approx"] < 0.15
    words = [f"fact{i:02d}" for i in range(40)]
    original = "The record: " + " ".join(words) + "."
    hops, cur = [], list(words)
    for _ in range(6):                                     # each hop drops ~15% of what is left, reorders the rest
        cur = [w for w in cur if rng.random() > 0.15]
        rng.shuffle(cur)
        hops.append("Summary of the record: " + " ".join(cur))
    lossy = chain_retention(original, hops)
    print(f"  planted lossy chain: retention {[round(r, 2) for r in lossy['retention']]}, Q {lossy['Q']:.3f}, "
          f"safe hops {lossy['safe_hops']}, max keys with sigma=2 refresh {lossy['max_keys_with_refresh']:.1f}")
    ok["planted lossy chain (~15% per hop) reports a finite safe-hop count near ln(0.5)/ln(0.85) = 4"] = (
        lossy["safe_hops"] is not None and 2 <= lossy["safe_hops"] <= 7 and 0.75 < lossy["Q"] < 0.93)
    shuffled = []
    for _ in range(5):
        w = list(words)
        rng.shuffle(w)
        shuffled.append("In other words, the record says " + ", ".join(w) + ".")
    clean = chain_retention(original, shuffled)
    ok["lossless chain (reworded, reordered) reports nothing lost"] = (
        clean["safe_hops"] is None and clean["Q"] == 1.0 and clean["lost_at_hop"] is None)
    try:
        critical_rate(0.8, 50)
        ok["planted bad input (sigma 0.8, no advantage) is rejected"] = False
    except ValueError:
        ok["planted bad input (sigma 0.8, no advantage) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "chain" and len(argv) >= 3:
        rd = lambda p: Path(p).read_text(encoding="utf-8")
        r = chain_retention(rd(argv[1]), [rd(p) for p in argv[2:]])
        print(f"{r['keys']} key tokens; retention per hop {[round(x, 3) for x in r['retention']]}")
        print(r["verdict"])
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
