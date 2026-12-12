"""bloom - a space-efficient set that answers "definitely not" or "probably yes" (backs bloom-filter).

A Bloom filter stores set membership in a fixed bit array using k hash functions. It never gives a false
NEGATIVE (if it says "not in", the item was never added), and gives false positives at a rate you choose up
front. Size it from the expected number of items n and the target false-positive rate: m = -n ln p / (ln 2)^2
bits, k = (m/n) ln 2 hashes. Great for "have I seen this before?" over huge streams in tiny memory. Pure stdlib
(sha256 double hashing).

    from bloom import BloomFilter
    bf = BloomFilter.for_capacity(n=100_000, fp_rate=0.01)
    bf.add("AAPL-2026-10-15"); "AAPL-2026-10-15" in bf     # True
    python bloom.py --selftest
"""
from __future__ import annotations

import hashlib
import math
import sys


class BloomFilter:
    def __init__(self, m_bits: int, k: int):
        if m_bits < 1 or k < 1:
            raise ValueError("need m_bits >= 1 and k >= 1")
        self.m, self.k = m_bits, k
        self.bits = bytearray((m_bits + 7) // 8)
        self.n_added = 0

    @classmethod
    def for_capacity(cls, n: int, fp_rate: float):
        m = max(1, int(math.ceil(-n * math.log(fp_rate) / (math.log(2) ** 2))))
        k = max(1, int(round(m / n * math.log(2))))
        return cls(m, k)

    def _idx(self, item):
        h = hashlib.sha256(str(item).encode("utf-8")).digest()
        h1 = int.from_bytes(h[:8], "big")
        h2 = int.from_bytes(h[8:16], "big") | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, item):
        for i in self._idx(item):
            self.bits[i // 8] |= 1 << (i % 8)
        self.n_added += 1

    def __contains__(self, item):
        return all(self.bits[i // 8] & (1 << (i % 8)) for i in self._idx(item))

    def expected_fp_rate(self) -> float:
        return (1 - math.exp(-self.k * self.n_added / self.m)) ** self.k

    def union(self, other: "BloomFilter") -> "BloomFilter":
        if (self.m, self.k) != (other.m, other.k):
            raise ValueError("can only union filters with the same m and k")
        out = BloomFilter(self.m, self.k)
        out.bits = bytearray(a | b for a, b in zip(self.bits, other.bits))
        out.n_added = self.n_added + other.n_added
        return out


def _selftest() -> bool:
    ok = {}
    bf = BloomFilter.for_capacity(2000, 0.01)
    added = [f"item-{i}" for i in range(2000)]
    for x in added:
        bf.add(x)
    ok["no false negatives - every added item is found"] = all(x in bf for x in added)
    unseen = [f"other-{i}" for i in range(5000)]
    fp = sum(1 for x in unseen if x in bf) / len(unseen)
    ok["measured false-positive rate is near the 1% target (< 2%)"] = (fp < 0.02)
    ok["sizing formula gives ~9.6 bits per item and k ~7 for 1%"] = (abs(bf.m / 2000 - 9.585) < 0.05 and bf.k == 7)
    ok["an empty filter contains nothing"] = ("anything" not in BloomFilter(1000, 3))
    a, b = BloomFilter(4096, 4), BloomFilter(4096, 4)
    a.add("x")
    b.add("y")
    u = a.union(b)
    ok["a union contains members of both"] = ("x" in u and "y" in u)
    bad = False
    try:
        a.union(BloomFilter(100, 4))
    except ValueError:
        bad = True
    ok["union of mismatched filters is refused"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  measured fp={fp:.4f}, expected={bf.expected_fp_rate():.4f}, m={bf.m}, k={bf.k}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
