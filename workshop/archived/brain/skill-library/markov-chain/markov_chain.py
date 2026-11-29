"""markov_chain.py - discrete Markov chain toolkit (pure stdlib).

    estimate(seq, alpha=0)          -> transition matrix P (+ states, counts)
    validate(P)                     -> raises ValueError on a non-stochastic matrix
    steady_state(P, method)         -> pi with pi = pi P   ("solve" or "power")
    n_step(P, n)                    -> P^n
    hitting_times(P, target)        -> expected steps to first reach target, per start state
    mean_recurrence(P, target)      -> expected return time (= 1/pi[target] for ergodic chains)
    independence_test(seq, B, seed) -> chi-square of transition table vs shuffled-sequence null

Usage:
    python markov_chain.py --selftest
    python markov_chain.py states.txt --alpha 1 --shuffles 499 --seed 0
    (states.txt: one state label per line, or whitespace/comma separated)
"""
import json
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "matrix-lite"))

from matrix_lite import matmul as _matmul, solve    # noqa: E402


# ---------- linear algebra helpers ----------

def _solve(A, b):
    """x with A x = b (matrix_lite.solve). A is n x n."""
    try:
        return solve(A, [float(v) for v in b])
    except ValueError:
        raise ValueError("singular system (chain may be reducible)") from None


# ---------- core ----------

def validate(P, tol=1e-9):
    if not isinstance(P, (list, tuple)) or not P:
        raise ValueError("P must be a non-empty square matrix")
    n = len(P)
    for i, row in enumerate(P):
        if len(row) != n:
            raise ValueError("P is not square (row %d has %d entries)" % (i, len(row)))
        for x in row:
            if not isinstance(x, (int, float)) or not math.isfinite(x) or x < -tol:
                raise ValueError("row %d has an invalid entry %r" % (i, x))
        s = sum(row)
        if abs(s - 1.0) > tol:
            raise ValueError("row %d sums to %.12g, not 1" % (i, s))
    return True


def estimate(seq, alpha=0.0, states=None):
    """Transition matrix from a state sequence. alpha = Laplace pseudo-count.

    Rows with no outgoing transitions and alpha == 0 are set uniform and listed
    in 'empty_rows' (they carry no information - say so, don't hide it).
    """
    seq = list(seq)
    if len(seq) < 2:
        raise ValueError("need at least 2 observations")
    if alpha < 0:
        raise ValueError("alpha must be >= 0")
    if states is None:
        states = sorted(set(seq), key=lambda s: (str(type(s)), s))
    idx = {s: i for i, s in enumerate(states)}
    for s in seq:
        if s not in idx:
            raise ValueError("state %r not in states" % (s,))
    n = len(states)
    C = [[0] * n for _ in range(n)]
    for a, b in zip(seq, seq[1:]):
        C[idx[a]][idx[b]] += 1
    P, empty = [], []
    for i in range(n):
        tot = sum(C[i]) + alpha * n
        if tot == 0:
            P.append([1.0 / n] * n)
            empty.append(states[i])
        else:
            P.append([(C[i][j] + alpha) / tot for j in range(n)])
    return {"states": states, "P": P, "counts": C, "empty_rows": empty}


def steady_state(P, method="solve", tol=1e-13, max_iter=100000):
    validate(P)
    n = len(P)
    if method == "solve":
        # pi (P - I) = 0  with sum(pi) = 1: replace last equation by normalisation
        A = [[P[j][i] - (1.0 if i == j else 0.0) for j in range(n)] for i in range(n)]
        A[-1] = [1.0] * n
        b = [0.0] * (n - 1) + [1.0]
        return _solve(A, b)
    if method == "power":
        pi = [1.0 / n] * n
        for _ in range(max_iter):
            new = [sum(pi[i] * P[i][j] for i in range(n)) for j in range(n)]
            new = [0.5 * (a + b) for a, b in zip(new, pi)]   # lazy chain: handles periodicity
            if max(abs(a - b) for a, b in zip(new, pi)) < tol:
                return new
            pi = new
        raise ValueError("power iteration did not converge")
    raise ValueError("method must be 'solve' or 'power'")


def n_step(P, n):
    validate(P)
    if n < 0 or int(n) != n:
        raise ValueError("n must be a non-negative integer")
    k = len(P)
    R = [[1.0 if i == j else 0.0 for j in range(k)] for i in range(k)]
    B = [list(r) for r in P]
    while n:
        if n & 1:
            R = _matmul(R, B)
        B = _matmul(B, B)
        n >>= 1
    return R


def hitting_times(P, target):
    """h[i] = expected steps to first reach `target` (index) from i; h[target] = 0."""
    validate(P)
    n = len(P)
    others = [i for i in range(n) if i != target]
    if not others:
        return [0.0]
    A = [[(1.0 if i == j else 0.0) - P[i][j] for j in others] for i in others]
    h_o = _solve(A, [1.0] * len(others))
    h = [0.0] * n
    for k, i in enumerate(others):
        h[i] = h_o[k]
    return h


def mean_recurrence(P, target):
    h = hitting_times(P, target)
    return 1.0 + sum(P[target][j] * h[j] for j in range(len(P)))


def _chi2(seq_idx, n):
    C = [[0] * n for _ in range(n)]
    for a, b in zip(seq_idx, seq_idx[1:]):
        C[a][b] += 1
    N = len(seq_idx) - 1
    rows = [sum(r) for r in C]
    cols = [sum(C[i][j] for i in range(n)) for j in range(n)]
    x = 0.0
    for i in range(n):
        for j in range(n):
            e = rows[i] * cols[j] / N
            if e > 0:
                x += (C[i][j] - e) ** 2 / e
    return x


def independence_test(seq, shuffles=199, seed=0):
    """Is the next state dependent on the current one?

    Statistic: Pearson chi-square of the (from, to) transition table vs the
    product of its margins. Null: the same sequence shuffled (kills order, keeps
    the state frequencies). p = (1 + #null >= obs) / (shuffles + 1).
    """
    seq = list(seq)
    if len(seq) < 3:
        raise ValueError("need at least 3 observations")
    states = sorted(set(seq), key=lambda s: (str(type(s)), s))
    idx = {s: i for i, s in enumerate(states)}
    s_idx = [idx[s] for s in seq]
    n = len(states)
    obs = _chi2(s_idx, n)
    rng = random.Random(seed)
    work = list(s_idx)
    ge = 0
    null = []
    for _ in range(shuffles):
        rng.shuffle(work)
        v = _chi2(work, n)
        null.append(v)
        if v >= obs - 1e-12:
            ge += 1
    null.sort()
    return {"chi2": obs, "df": (n - 1) ** 2, "p_value": (1 + ge) / (shuffles + 1),
            "null_median": null[len(null) // 2] if null else None, "shuffles": shuffles}


def simulate(P, steps, start=0, seed=0):
    validate(P)
    rng = random.Random(seed)
    s, out = start, [start]
    for _ in range(steps - 1):
        u, acc = rng.random(), 0.0
        nxt = len(P) - 1
        for j, p in enumerate(P[s]):
            acc += p
            if u < acc:
                nxt = j
                break
        s = nxt
        out.append(s)
    return out


# ---------- selftest ----------

def _selftest():
    ok_all = True

    def check(name, cond, detail=""):
        nonlocal ok_all
        print(("PASS " if cond else "FAIL ") + name + (("  " + detail) if detail else ""))
        ok_all = ok_all and bool(cond)

    P = [[0.7, 0.2, 0.1],
         [0.3, 0.5, 0.2],
         [0.2, 0.3, 0.5]]
    seq = simulate(P, 20000, seed=1)
    est = estimate(seq)
    err = max(abs(est["P"][i][j] - P[i][j]) for i in range(3) for j in range(3))
    check("recovers_known_3state_matrix", err < 0.03, "max |P_hat - P| = %.4f" % err)

    pi = steady_state(P, "solve")
    pi2 = steady_state(P, "power")
    piP = [sum(pi[i] * P[i][j] for i in range(3)) for j in range(3)]
    res = max(abs(a - b) for a, b in zip(pi, piP))
    agree = max(abs(a - b) for a, b in zip(pi, pi2))
    check("steady_state_pi_equals_piP", res < 1e-12 and agree < 1e-9 and abs(sum(pi) - 1) < 1e-12,
          "pi = [%s], |pi - piP| = %.1e, solve vs power %.1e"
          % (", ".join("%.5f" % x for x in pi), res, agree))

    mr = [mean_recurrence(P, k) for k in range(3)]
    kac = max(abs(mr[k] - 1.0 / pi[k]) for k in range(3))
    check("mean_recurrence_equals_1_over_pi", kac < 1e-9,
          "recurrence [%s]" % ", ".join("%.4f" % x for x in mr))

    a, b = 0.1, 0.3
    h = hitting_times([[1 - a, a], [b, 1 - b]], 1)
    check("hitting_time_two_state_is_1_over_a", abs(h[0] - 1 / a) < 1e-9, "h(0->1) = %.6f" % h[0])

    P50 = n_step(P, 50)
    P1 = n_step(P, 1)
    conv = max(abs(P50[i][j] - pi[j]) for i in range(3) for j in range(3))
    check("n_step_P1_is_P_and_Pn_rows_to_pi",
          P1 == [list(map(float, r)) for r in P] and conv < 1e-9
          and all(abs(sum(r) - 1) < 1e-12 for r in P50), "max |P^50 - pi| = %.1e" % conv)

    rng = random.Random(5)
    iid = [rng.choice("abc") for _ in range(3000)]
    t_iid = independence_test(iid, shuffles=199, seed=2)
    check("iid_shuffled_sequence_not_flagged", t_iid["p_value"] > 0.05,
          "chi2 %.2f, p = %.3f" % (t_iid["chi2"], t_iid["p_value"]))

    t_dep = independence_test(seq[:3000], shuffles=199, seed=2)
    check("dependent_chain_is_flagged", t_dep["p_value"] <= 0.01,
          "chi2 %.1f vs null median %.1f, p = %.3f"
          % (t_dep["chi2"], t_dep["null_median"], t_dep["p_value"]))

    raised = 0
    for badP in ([[0.5, 0.4], [0.5, 0.5]],      # row sums to 0.9
                 [[1.2, -0.2], [0.5, 0.5]],     # negative entry
                 [[1.0, 0.0]]):                 # not square
        try:
            steady_state(badP)
        except ValueError:
            raised += 1
    check("planted_bad_matrix_rejected", raised == 3, "%d/3 raised" % raised)

    sm = estimate(["x", "x", "y"], alpha=1.0, states=["x", "y", "z"])
    e0 = estimate(["x", "x", "y"], alpha=0.0, states=["x", "y", "z"])
    check("laplace_smoothing_and_empty_rows",
          all(p > 0 for r in sm["P"] for p in r) and abs(sm["P"][0][0] - 2 / 5) < 1e-12
          and e0["empty_rows"] == ["y", "z"] and e0["P"][0][2] == 0.0)

    return ok_all


def _load(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read().replace(",", " ").split()


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    p = argparse.ArgumentParser(description="Markov chain toolkit")
    p.add_argument("file")
    p.add_argument("--alpha", type=float, default=0.0)
    p.add_argument("--shuffles", type=int, default=199)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--nstep", type=int, default=0)
    a = p.parse_args(argv)
    seq = _load(a.file)
    est = estimate(seq, alpha=a.alpha)
    P = est["P"]
    out = {"states": est["states"], "P": P, "counts": est["counts"], "empty_rows": est["empty_rows"]}
    try:
        pi = steady_state(P)
        out["steady_state"] = pi
        out["mean_recurrence"] = [mean_recurrence(P, k) for k in range(len(P))]
    except ValueError as e:
        out["steady_state"] = "unavailable: %s" % e
    if a.nstep:
        out["P_n"] = n_step(P, a.nstep)
    out["independence_test"] = independence_test(seq, a.shuffles, a.seed)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
