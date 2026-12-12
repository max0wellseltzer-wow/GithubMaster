"""pbo - the probability your best backtest is overfit, by combinatorially symmetric cross-validation (backs pbo-overfit).

Bailey, Borwein, Lopez de Prado & Zhu's PBO asks: if you pick the strategy that did best in-sample, how often
does it land in the BOTTOM half out-of-sample? Split the time rows into S blocks; for every way of choosing half
the blocks as in-sample (the rest out-of-sample), pick the IS winner and record its relative OOS rank as a logit.
PBO = the fraction of splits where the IS winner was below the OOS median. ~0.5 means selection is a coin flip
(pure overfitting / no skill); near 0 means the in-sample winner genuinely carries out of sample. Uses every
symmetric split, so it needs no arbitrary single holdout. Pure stdlib.

    from pbo import pbo
    pbo(returns_matrix, blocks=8)     # rows = time, cols = strategies -> {pbo, n_splits, logits}
    python pbo.py --selftest
"""
from __future__ import annotations

import itertools
import math
import random
import sys


def _score(rows):
    """Mean return per column over the given rows (the selection metric)."""
    n = len(rows)
    return [sum(col) / n for col in zip(*rows)]


def pbo(matrix, blocks: int = 8) -> dict:
    """matrix: T rows (time) x N columns (strategies). blocks must be even, >= 2, <= T."""
    T = len(matrix)
    N = len(matrix[0]) if T else 0
    if blocks < 2 or blocks % 2 or blocks > T or N < 2:
        raise ValueError("need an even number of blocks (2..T) and at least 2 strategies")
    edges = [round(i * T / blocks) for i in range(blocks + 1)]
    chunks = [matrix[edges[i]:edges[i + 1]] for i in range(blocks)]
    logits = []
    for is_idx in itertools.combinations(range(blocks), blocks // 2):
        is_rows = [r for i in is_idx for r in chunks[i]]
        oos_rows = [r for i in range(blocks) if i not in is_idx for r in chunks[i]]
        is_s, oos_s = _score(is_rows), _score(oos_rows)
        best = max(range(N), key=lambda j: is_s[j])
        rank = sum(1 for j in range(N) if oos_s[j] < oos_s[best]) + 1      # 1 = worst ... N = best
        w = rank / (N + 1)
        logits.append(math.log(w / (1 - w)))
    p = sum(1 for lam in logits if lam < 0) / len(logits)
    return {"pbo": round(p, 4), "n_splits": len(logits), "median_logit": round(sorted(logits)[len(logits) // 2], 4),
            "logits": logits}


def _selftest() -> bool:
    ok = {}
    rng = random.Random(7)
    T, N = 400, 20
    noise = [[rng.gauss(0, 0.01) for _ in range(N)] for _ in range(T)]
    r_noise = pbo(noise, blocks=8)
    ok["pure-noise strategies: PBO is a coin flip (0.3..0.7)"] = (0.3 <= r_noise["pbo"] <= 0.7)
    ok["it uses every symmetric split (C(8,4) = 70)"] = (r_noise["n_splits"] == 70)
    edge = [[rng.gauss(0.003 if j == 0 else 0.0, 0.01) for j in range(N)] for _ in range(T)]
    r_edge = pbo(edge, blocks=8)
    ok["one real edge among noise: the IS winner carries OOS (PBO < 0.1)"] = (r_edge["pbo"] < 0.1)
    ok["a real edge gives a positive median logit, above the noise case"] = (
        r_edge["median_logit"] > 0 and r_edge["median_logit"] > r_noise["median_logit"])
    ok["deterministic"] = (pbo(noise, 8)["pbo"] == r_noise["pbo"])
    bad = False
    try:
        pbo(noise, blocks=7)
    except ValueError:
        bad = True
    ok["an odd number of blocks is rejected"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  noise PBO={r_noise['pbo']}  real-edge PBO={r_edge['pbo']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
