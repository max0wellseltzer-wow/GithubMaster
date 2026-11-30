"""pair_production - birth a statistic together with its matched null, inseparably (part of the signal-nulls skill).

Reproduction here is physics: a photon in a strong field produces an electron AND a positron together - you
cannot make one without the other. Apply it to inference: this computes a signal's statistic (the particle)
and its matched shuffle null (the antiparticle) in a single call, so by construction you never get a number
without the null that says whether it means anything. Anti-p-hacking by API design. The statistic must be one
a shuffle can destroy (an ordering/autocorrelation effect), or the null is vacuous. Pure stdlib.

    from pair_production import produce_pair, lag1_autocov
    python pair_production.py --selftest   # 6/6; a real effect gets a small p, pure noise ~0.5
"""
from __future__ import annotations

import random
import sys


def lag1_autocov(v: list[float]) -> float:
    """A shuffle-SENSITIVE statistic: mean of v[i]*v[i-1]. Time order matters, so a permutation destroys it
    (unlike a plain mean, which a permutation leaves unchanged - that would make the null vacuous)."""
    if len(v) < 2:
        return 0.0
    return sum(v[i] * v[i - 1] for i in range(1, len(v))) / (len(v) - 1)


def produce_pair(values: list[float], stat=lag1_autocov, draws: int = 500, seed: int = 0) -> dict:
    """Create the particle (stat on the real series) and the antiparticle (stat on `draws` time-shuffles)
    together. p = share of the null at least as extreme as the real stat. Returns BOTH, always - the whole
    point is that the statistic cannot be obtained without its null."""
    rng = random.Random(seed)
    particle = stat(values)
    null = []
    for _ in range(draws):
        s = values[:]
        rng.shuffle(s)
        null.append(stat(s))
    ge = sum(1 for x in null if x >= particle) / len(null)
    nm = sorted(null)
    return {"particle": particle, "antiparticle_median": nm[len(nm) // 2],
            "p_right": ge, "draws": draws,
            "verdict": "signal (stands out from its null)" if ge <= 0.05 else "indistinguishable from null"}


def _ar1(n, phi, seed):
    rng = random.Random(seed)
    x, prev = [], 0.0
    for _ in range(n):
        prev = phi * prev + rng.gauss(0, 1)
        x.append(prev)
    return x


def _selftest() -> bool:
    ok = {}
    # a positively autocorrelated series: real lag-1 autocov is high, shuffles destroy it -> small p
    sig = _ar1(1500, 0.6, seed=1)
    pr = produce_pair(sig, draws=400, seed=7)
    ok["both particle AND antiparticle are returned"] = ("particle" in pr and "antiparticle_median" in pr)
    ok["a real effect stands out from its null (p small)"] = (pr["p_right"] <= 0.05)
    ok["the null is centered near zero (shuffle destroyed the structure)"] = (abs(pr["antiparticle_median"]) < abs(pr["particle"]) / 2)
    # pure iid noise: real stat is not special -> p near 0.5, verdict indistinguishable
    noise = _ar1(1500, 0.0, seed=2)
    pr2 = produce_pair(noise, draws=400, seed=8)
    ok["pure noise is indistinguishable from its null (p ~ 0.5)"] = (0.2 <= pr2["p_right"] <= 0.8)
    ok["noise verdict says indistinguishable"] = (pr2["verdict"].startswith("indistinguishable"))
    ok["deterministic"] = (produce_pair(sig, draws=400, seed=7)["p_right"] == pr["p_right"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  signal p={pr['p_right']:.3f}  noise p={pr2['p_right']:.3f}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("pair_production is a library: from pair_production import produce_pair, lag1_autocov")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
