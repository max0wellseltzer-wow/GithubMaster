"""hmm - detect hidden market regimes with a Gaussian hidden Markov model, WITHOUT look-ahead (backs hmm-regimes).

A hidden Markov model assumes the series is driven by an unobserved regime (calm / turbulent, up / down) that
persists for a while and then switches, each regime emitting values from its own Gaussian. fit() learns the
regime means, variances and switching probabilities by Baum-Welch (EM, computed in log space). Then two very
different readouts:
  * viterbi()        - the single most likely regime path using the WHOLE series. Uses the future: fine for
                       describing history, LOOK-AHEAD if used to trade.
  * filtered_probs() - P(regime at t | data up to t only). Causal: adding future data never changes the past
                       value. This is the only readout fit for a live or backtested signal.
States are sorted by mean, so state 0 is always the lowest-mean regime. Pure stdlib.

    from hmm import fit, viterbi, filtered_probs
    m = fit(returns, k=2)               # -> {means, vars, trans, start, loglik_history}
    filtered_probs(returns, m)          # causal regime probabilities
    python hmm.py --selftest
"""
from __future__ import annotations

import math
import sys

LOG2PI = math.log(2 * math.pi)


def _lse(xs):
    m = max(xs)
    if m == -math.inf:
        return -math.inf
    return m + math.log(sum(math.exp(x - m) for x in xs))


def _logemit(x, mu, var):
    return -0.5 * (LOG2PI + math.log(var) + (x - mu) ** 2 / var)


def _forward(obs, m):
    k = len(m["means"])
    la = [[0.0] * k for _ in obs]
    lA = [[math.log(max(p, 1e-300)) for p in row] for row in m["trans"]]
    for i in range(k):
        la[0][i] = math.log(max(m["start"][i], 1e-300)) + _logemit(obs[0], m["means"][i], m["vars"][i])
    for t in range(1, len(obs)):
        for i in range(k):
            la[t][i] = _logemit(obs[t], m["means"][i], m["vars"][i]) + _lse([la[t - 1][j] + lA[j][i] for j in range(k)])
    return la, lA


def fit(obs, k: int = 2, iters: int = 60, min_var: float = 1e-6) -> dict:
    T = len(obs)
    if k < 1 or T < 2 * k:
        raise ValueError("need k >= 1 and at least 2k observations")
    s = sorted(obs)
    mean_all = sum(obs) / T
    var_all = max(sum((x - mean_all) ** 2 for x in obs) / T, min_var)
    m = {"means": [s[int((i + 0.5) * T / k)] for i in range(k)], "vars": [var_all] * k,
         "trans": [[0.9 if i == j else 0.1 / max(k - 1, 1) for j in range(k)] for i in range(k)] if k > 1 else [[1.0]],
         "start": [1.0 / k] * k}
    hist = []
    for _ in range(iters):
        la, lA = _forward(obs, m)
        lb = [[0.0] * k for _ in obs]
        for t in range(T - 2, -1, -1):
            for i in range(k):
                lb[t][i] = _lse([lA[i][j] + _logemit(obs[t + 1], m["means"][j], m["vars"][j]) + lb[t + 1][j]
                                 for j in range(k)])
        ll = _lse(la[-1])
        hist.append(ll)
        g = [[math.exp(la[t][i] + lb[t][i] - ll) for i in range(k)] for t in range(T)]
        xi_sum = [[0.0] * k for _ in range(k)]
        for t in range(T - 1):
            for i in range(k):
                for j in range(k):
                    xi_sum[i][j] += math.exp(la[t][i] + lA[i][j] + _logemit(obs[t + 1], m["means"][j], m["vars"][j])
                                             + lb[t + 1][j] - ll)
        new_means, new_vars = [], []
        for i in range(k):
            w = sum(g[t][i] for t in range(T)) or 1e-300
            mu = sum(g[t][i] * obs[t] for t in range(T)) / w
            new_means.append(mu)
            new_vars.append(max(sum(g[t][i] * (obs[t] - mu) ** 2 for t in range(T)) / w, min_var))
        trans = []
        for i in range(k):
            row = sum(xi_sum[i]) or 1e-300
            trans.append([xi_sum[i][j] / row for j in range(k)])
        m = {"means": new_means, "vars": new_vars, "trans": trans, "start": g[0]}
    order = sorted(range(k), key=lambda i: m["means"][i])
    return {"means": [m["means"][i] for i in order], "vars": [m["vars"][i] for i in order],
            "trans": [[m["trans"][i][j] for j in order] for i in order],
            "start": [m["start"][i] for i in order], "loglik_history": hist}


def viterbi(obs, m) -> list:
    """Most likely regime path given the WHOLE series (uses future data - descriptive only)."""
    k = len(m["means"])
    lA = [[math.log(max(p, 1e-300)) for p in row] for row in m["trans"]]
    d = [math.log(max(m["start"][i], 1e-300)) + _logemit(obs[0], m["means"][i], m["vars"][i]) for i in range(k)]
    back = []
    for t in range(1, len(obs)):
        nd, bp = [], []
        for i in range(k):
            j = max(range(k), key=lambda jj: d[jj] + lA[jj][i])
            bp.append(j)
            nd.append(d[j] + lA[j][i] + _logemit(obs[t], m["means"][i], m["vars"][i]))
        d = nd
        back.append(bp)
    state = max(range(k), key=lambda i: d[i])
    path = [state]
    for bp in reversed(back):
        state = bp[state]
        path.append(state)
    return path[::-1]


def filtered_probs(obs, m) -> list:
    """P(state | obs[0..t]) for each t - causal (no future data), the only readout fit for trading."""
    la, _ = _forward(obs, m)
    out = []
    for row in la:
        z = _lse(row)
        out.append([math.exp(v - z) for v in row])
    return out


def _selftest() -> bool:
    import random
    ok = {}
    rng = random.Random(5)
    truth, obs, st = [], [], 0
    for _ in range(400):
        if rng.random() < 0.03:
            st = 1 - st
        truth.append(st)
        obs.append(rng.gauss([-1.0, 1.0][st], 0.5))
    m = fit(obs, k=2, iters=40)
    ok["recovers the two regime means (~-1 and ~+1)"] = (abs(m["means"][0] + 1) < 0.2 and abs(m["means"][1] - 1) < 0.2)
    ok["learns that regimes are sticky (diagonal > 0.85)"] = (m["trans"][0][0] > 0.85 and m["trans"][1][1] > 0.85)
    path = viterbi(obs, m)
    acc = sum(p == t for p, t in zip(path, truth)) / len(truth)
    ok["viterbi labels the true regimes (> 90% accuracy)"] = (acc > 0.90)
    h = m["loglik_history"]
    ok["EM never decreases the log-likelihood"] = all(h[i + 1] >= h[i] - 1e-6 for i in range(len(h) - 1))
    fp_short = filtered_probs(obs[:200], m)
    fp_long = filtered_probs(obs, m)
    ok["filtered probs are causal (future data never changes the past)"] = all(
        abs(a - b) < 1e-12 for ra, rb in zip(fp_short, fp_long[:200]) for a, b in zip(ra, rb))
    bad = False
    try:
        fit([0.1, 0.2, 0.3], k=2)
    except ValueError:
        bad = True
    ok["too few observations for k regimes is rejected"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  means={[round(x, 3) for x in m['means']]} stay={[round(m['trans'][i][i], 3) for i in range(2)]} acc={acc:.3f}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
