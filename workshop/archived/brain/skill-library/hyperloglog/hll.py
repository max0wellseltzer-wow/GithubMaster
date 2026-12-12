"""hll - estimate how many DISTINCT items a huge stream contains, in kilobytes of memory (backs hyperloglog).

Counting distinct items exactly needs memory proportional to the count. HyperLogLog estimates it with m small
registers: hash each item, use the first p bits to pick a register, and record the longest run of leading zeros
seen in the rest - rare long runs imply many distinct items. The harmonic mean of the registers gives the
estimate with ~1.04/sqrt(m) relative error (p=12 -> m=4096 registers -> ~1.6%), small counts are corrected by
linear counting, duplicates never inflate it, and two sketches MERGE into the sketch of the union. Pure stdlib.

    from hll import HyperLogLog
    h = HyperLogLog(p=12)
    for x in stream: h.add(x)
    h.count(); h.merge(other)
    python hll.py --selftest
"""
from __future__ import annotations

import hashlib
import math
import sys


class HyperLogLog:
    def __init__(self, p: int = 12):
        if not 4 <= p <= 18:
            raise ValueError("p must be between 4 and 18")
        self.p, self.m = p, 1 << p
        self.reg = [0] * self.m
        self.alpha = {16: 0.673, 32: 0.697, 64: 0.709}.get(self.m, 0.7213 / (1 + 1.079 / self.m))

    def add(self, item):
        x = int.from_bytes(hashlib.sha256(str(item).encode("utf-8")).digest()[:8], "big")
        idx = x >> (64 - self.p)
        rest = (x << self.p) & ((1 << 64) - 1)
        rank = 1
        while rank <= 64 - self.p and not (rest & (1 << 63)):
            rank += 1
            rest = (rest << 1) & ((1 << 64) - 1)
        if rank > self.reg[idx]:
            self.reg[idx] = rank

    def count(self) -> float:
        raw = self.alpha * self.m * self.m / sum(2.0 ** -r for r in self.reg)
        zeros = self.reg.count(0)
        if raw <= 2.5 * self.m and zeros:
            return self.m * math.log(self.m / zeros)       # linear counting for small cardinalities
        return raw

    def merge(self, other: "HyperLogLog") -> "HyperLogLog":
        if other.p != self.p:
            raise ValueError("can only merge sketches with the same p")
        out = HyperLogLog(self.p)
        out.reg = [max(a, b) for a, b in zip(self.reg, other.reg)]
        return out


def _selftest() -> bool:
    ok = {}
    h = HyperLogLog(p=12)
    for i in range(20000):
        h.add(f"user-{i}")
    est = h.count()
    ok["estimates 20,000 distinct within 5%"] = (abs(est - 20000) / 20000 < 0.05)
    before = h.count()
    for i in range(20000):
        h.add(f"user-{i}")                       # every item again
    ok["duplicates do not inflate the count"] = (h.count() == before)
    small = HyperLogLog(p=12)
    for i in range(100):
        small.add(i)
    ok["small counts are accurate (linear counting, 100 within 5%)"] = (abs(small.count() - 100) < 5)
    a, b = HyperLogLog(10), HyperLogLog(10)
    for i in range(0, 6000):
        a.add(i)
    for i in range(3000, 9000):
        b.add(i)
    ok["merging two sketches estimates the union (9,000 within 8%)"] = (abs(a.merge(b).count() - 9000) / 9000 < 0.08)
    bad = False
    try:
        a.merge(HyperLogLog(12))
    except ValueError:
        bad = True
    ok["merging sketches of different precision is refused"] = bad
    ok["memory is m registers (4,096 for p=12), not one slot per item"] = (len(h.reg) == 4096)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  20,000 distinct -> estimate {est:.0f} ({(est - 20000) / 200:.2f}% off)")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
