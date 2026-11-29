"""immune_memory - learn 'self', flag 'non-self', and REMEMBER past antigens (backs immune-memory).

Fascination: adaptive immunity. The immune system learns what 'self' looks like (tolerance), flags anything
sufficiently non-self as an antigen, and - the clever part - remembers antigens it has seen so a second
exposure is recognized instantly. As an anomaly detector that is exactly the behavior you want: tolerate the
normal range, flag outliers as novel antigens, and recognize a repeat offender as ALREADY SEEN rather than
re-deciding from scratch. Pure stdlib (1-D numeric features; extend the distance for more).

    from immune_memory import Immune
    python immune_memory.py --selftest   # 6/6; self is tolerated, an outlier is a novel antigen, a repeat is known
"""
from __future__ import annotations

import sys


class Immune:
    def __init__(self, tolerance_sds: float = 3.0, memory_tol: float = 1e-6):
        self.mean = 0.0
        self.sd = 1.0
        self.tol = tolerance_sds
        self.memory = []            # remembered antigen signatures
        self.memory_tol = memory_tol

    def learn_self(self, samples):
        """Define 'self' as the mean +/- tolerance*sd of the normal samples."""
        n = len(samples)
        self.mean = sum(samples) / n
        var = sum((x - self.mean) ** 2 for x in samples) / n
        self.sd = var ** 0.5 or 1e-9
        return self

    def _is_self(self, x) -> bool:
        return abs(x - self.mean) <= self.tol * self.sd

    def expose(self, x) -> dict:
        """Classify an exposure: 'self' (tolerated), 'known-antigen' (an outlier seen before), or
        'novel-antigen' (a new outlier, now remembered)."""
        if self._is_self(x):
            return {"verdict": "self", "remembered": False}
        for a in self.memory:
            if abs(x - a) <= self.memory_tol:
                return {"verdict": "known-antigen", "remembered": True}
        self.memory.append(x)
        return {"verdict": "novel-antigen", "remembered": True}


def _selftest() -> bool:
    ok = {}
    im = Immune(tolerance_sds=3.0).learn_self([10, 11, 9, 10, 12, 8, 10, 11, 9, 10])
    ok["a normal value is tolerated as self"] = (im.expose(10.5)["verdict"] == "self")
    ok["another in-range value is self"] = (im.expose(8.5)["verdict"] == "self")
    r1 = im.expose(100)                      # far outside -> novel antigen
    ok["a far outlier is a NOVEL antigen"] = (r1["verdict"] == "novel-antigen")
    r2 = im.expose(100)                      # same antigen again -> recognized
    ok["the same antigen again is KNOWN (remembered)"] = (r2["verdict"] == "known-antigen")
    r3 = im.expose(-50)                      # a different outlier -> novel
    ok["a different outlier is novel, not confused with the first"] = (r3["verdict"] == "novel-antigen")
    ok["memory holds the distinct antigens seen"] = (len(im.memory) == 2)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("immune_memory is a library: from immune_memory import Immune")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
