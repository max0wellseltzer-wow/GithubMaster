---
name: consistent-hash
description: Assign keys to nodes/workers/shards with a consistent-hash ring (virtual nodes) so adding or removing a node moves only ~1/n of the keys instead of nearly all of them. Use this whenever Max shards a cache or dataset, spreads symbols/jobs across workers or processes, needs stable key-to-node assignment that survives scaling up or down, or asks "how do I partition this so adding a worker doesn't reshuffle everything?". Pairs with fission and capillary.
---

# consistent-hash

`hash(key) % n_nodes` looks fine until n changes: then almost every key moves, which empties every cache and rebalances everything at once. A consistent-hash ring puts each node at many points on a circle and sends each key to the next node clockwise. Adding a node only takes over the keys just before its points, about 1/(n+1) of the total. Removing a node only reassigns that node's keys.

## The tool (ships with this skill)

`consistent_hash.py` - pure stdlib (sha256), selftest 6/6:

```
from consistent_hash import Ring
ring = Ring(["w1", "w2", "w3"], vnodes=100)
ring.node_for("AAPL"); ring.add("w4"); ring.remove("w2"); ring.assignment(keys)
python consistent_hash.py --selftest   # adding a 5th node moved 20% of keys (modulo would move 80%)
```

## Uses

Use it for sharding a cache or dataset, assigning symbols to worker processes so work stays stable as you scale, or spreading jobs across machines. More `vnodes` gives a more even load. Every key that moves when you add a node moves to the NEW node, which the selftest checks, so nothing else gets disturbed. For a one-time balanced split into two, `fission` is simpler.
