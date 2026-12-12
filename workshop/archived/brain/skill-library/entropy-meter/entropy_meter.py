"""entropy_meter - measure the disorder of a distribution, and flag heat-death (backs the entropy-meter skill).

Fascination: thermodynamics and information theory. Shannon entropy measures how much STRUCTURE a distribution
has. Zero entropy = everything in one bucket (total order); maximum entropy = perfectly uniform (total
disorder, 'heat-death' - no bucket tells you anything). Most real distributions should sit in between, and
drift toward either extreme is a signal: toward concentration (one category swallowing the rest) or toward
heat-death (categories so even the grouping is meaningless). Pure stdlib.

    from entropy_meter import entropy, normalized_entropy, diagnose
    python entropy_meter.py --selftest   # 6/6; uniform flags heat-death, a spike flags concentration
"""
from __future__ import annotations

import math
import sys


def entropy(counts) -> float:
    """Shannon entropy (bits) of a distribution given raw counts (or any non-negative weights)."""
    total = sum(counts)
    if total <= 0:
        return 0.0
    ps = [c / total for c in counts if c > 0]
    return -sum(p * math.log2(p) for p in ps)


def normalized_entropy(counts) -> float:
    """Entropy scaled to 0..1 by the max possible for this many non-empty buckets (1 = perfectly uniform)."""
    k = sum(1 for c in counts if c > 0)
    if k <= 1:
        return 0.0
    return entropy(counts) / math.log2(k)


def diagnose(counts, low: float = 0.35, high: float = 0.95) -> dict:
    """Classify the distribution by its normalized entropy: concentrated (little diversity), structured, or
    heat-death (near-uniform, the grouping carries almost no information)."""
    ne = normalized_entropy(counts)
    state = ("concentrated (low diversity)" if ne < low else
             "heat-death (near-uniform, no structure)" if ne > high else "structured")
    return {"entropy_bits": round(entropy(counts), 4), "normalized": round(ne, 4),
            "buckets": sum(1 for c in counts if c > 0), "state": state}


def _selftest() -> bool:
    ok = {}
    ok["uniform over 4 buckets = 2 bits"] = (abs(entropy([1, 1, 1, 1]) - 2.0) < 1e-9)
    ok["all in one bucket = 0 bits (total order)"] = (entropy([9, 0, 0]) == 0.0)
    ok["uniform normalizes to 1.0 (max disorder)"] = (abs(normalized_entropy([3, 3, 3, 3]) - 1.0) < 1e-9)
    ok["uniform is flagged heat-death"] = (diagnose([5, 5, 5, 5])["state"].startswith("heat-death"))
    ok["a dominant spike is flagged concentrated"] = (diagnose([100, 1, 1, 1])["state"].startswith("concentrated"))
    ok["a middling mix is flagged structured"] = (diagnose([50, 25, 15, 10])["state"] == "structured")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("  examples:", diagnose([5, 5, 5, 5])["state"], "|", diagnose([100, 1, 1, 1])["state"],
          "|", diagnose([50, 25, 15, 10])["state"])
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("entropy_meter is a library: from entropy_meter import entropy, normalized_entropy, diagnose")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
