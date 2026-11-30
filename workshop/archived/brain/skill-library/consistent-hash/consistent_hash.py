"""consistent_hash - assign keys to nodes so adding/removing a node moves only ~1/n of the keys (backs consistent-hash).

Naive `hash(key) % n_nodes` reshuffles almost every key when n changes. A consistent-hash ring places each node
at many points ("virtual nodes") on a circle and sends a key to the next node clockwise; adding a node only steals
the keys between it and its predecessors (~1/(n+1) of them), and removing one only reassigns ITS keys. The
standard tool for sharding caches, partitioning work across workers, or spreading symbols across processes.
Deterministic (sha256), pure stdlib.

    from consistent_hash import Ring
    ring = Ring(["w1", "w2", "w3"], vnodes=100)
    ring.node_for("AAPL"); ring.add("w4"); ring.remove("w2")
    python consistent_hash.py --selftest
"""
from __future__ import annotations

import bisect
import hashlib
import sys


def _h(s: str) -> int:
    return int.from_bytes(hashlib.sha256(s.encode("utf-8")).digest()[:8], "big")


class Ring:
    def __init__(self, nodes=(), vnodes: int = 100):
        self.vnodes = vnodes
        self._keys, self._owner = [], {}
        for n in nodes:
            self.add(n)

    def add(self, node: str):
        for i in range(self.vnodes):
            k = _h(f"{node}#{i}")
            bisect.insort(self._keys, k)
            self._owner[k] = node

    def remove(self, node: str):
        dead = [k for k, n in self._owner.items() if n == node]
        for k in dead:
            del self._owner[k]
            self._keys.remove(k)

    def node_for(self, key: str) -> str:
        if not self._keys:
            raise ValueError("the ring has no nodes")
        i = bisect.bisect(self._keys, _h(key)) % len(self._keys)
        return self._owner[self._keys[i]]

    def assignment(self, keys) -> dict:
        return {k: self.node_for(k) for k in keys}


def _selftest() -> bool:
    ok = {}
    keys = [f"key-{i}" for i in range(4000)]
    ring = Ring(["n1", "n2", "n3", "n4"], vnodes=150)
    before = ring.assignment(keys)
    ring.add("n5")
    after = ring.assignment(keys)
    moved = sum(before[k] != after[k] for k in keys) / len(keys)
    ok["adding a 5th node moves only ~1/5 of keys (< 30%)"] = (moved < 0.30)
    ok["every moved key moved TO the new node"] = all(after[k] == "n5" for k in keys if before[k] != after[k])
    naive_moved = sum((_h(k) % 4) != (_h(k) % 5) for k in keys) / len(keys)
    ok["far fewer keys move than with modulo hashing (~80%)"] = (naive_moved > 0.7 and moved < naive_moved / 2)
    ring.remove("n2")
    after2 = ring.assignment(keys)
    ok["removing a node only reassigns that node's keys"] = all(after2[k] == after[k] for k in keys if after[k] != "n2")
    load = {}
    for k in keys:
        load[after2[k]] = load.get(after2[k], 0) + 1
    ok["load is reasonably balanced across nodes (each within 40% of fair share)"] = all(
        abs(c - len(keys) / len(load)) < 0.4 * len(keys) / len(load) for c in load.values())
    bad = False
    try:
        Ring().node_for("x")
    except ValueError:
        bad = True
    ok["an empty ring refuses lookups"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  moved on add: {moved:.3f} (modulo would move {naive_moved:.3f})")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
