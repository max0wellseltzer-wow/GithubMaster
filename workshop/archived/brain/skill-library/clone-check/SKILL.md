---
name: clone-check
description: Prove a copy is a faithful clone of its source - fingerprint both over a set of probes (same outputs for a function, same bytes for a file) so a drifted, stale, or incompletely-copied clone is caught before it is trusted. Use this whenever Max duplicates code/config/data, mirrors a pipeline to a new universe or asset, caches or snapshots something, forks a module, or asks "is this copy identical / up to date / safe to swap in?". The cloning operator of the cross-breed family; pairs with fast-path-proof.
---

# clone-check

Cloning only counts if the copy behaves like the original. The failure mode is quiet: a copy that drifted a line, went stale against its source, or copied incompletely looks fine until it gives a different answer in production. This proves identity instead of assuming it - fingerprint the parent and the clone over probes and compare.

## The tool (ships with this skill)

`clone_check.py` - pure stdlib, deterministic, selftest 6/6:

```
from clone_check import clones_match, fingerprint_callable, files_match, file_fingerprint
clones_match(parent_fn, clone_fn, probes)   # True iff identical outputs on every probe
files_match("src.py", "copy.py")            # True iff identical bytes
python clone_check.py src.py copy.py
```

- **fingerprint_callable(fn, probes)** - a content hash of the function's behavior (its outputs over the probes). Two callables with the same fingerprint are behaviorally identical on that probe set.
- **files_match / file_fingerprint** - the byte-level check for files/snapshots/caches.

## How to pick probes (this is the skill)

A clone-check is only as strong as its probes: choose inputs that exercise the edges the copy is most likely to drift on (boundaries, the empty case, the degenerate case, a few realistic values), not just one happy path. A matching fingerprint over weak probes proves little. For a cache or fast path that claims to equal a slow path, this is the equality proof - pair it with **fast-path-proof** (which also covers the incomplete/stale/damaged-cache cases).
