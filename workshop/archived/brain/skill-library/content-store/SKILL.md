---
name: content-store
description: Store bytes on disk by their sha256 - put returns the hash, identical content is stored once, blobs are sharded into objects/ab/..., every get re-hashes and raises on bit-rot or tampering, verify-all scans the whole store, named refs (ref -> hash) update atomically via temp file + os.replace, and gc deletes blobs no ref points at (with a dry run). Use this whenever Max caches downloaded data snapshots, wants a backtest or report to be reproducible from the exact bytes it used, asks "is this the same file as last time?", "did the cache get corrupted?", "pin the data this result came from", needs to dedup repeated downloads, or wants to keep dated snapshots (prices-2026-10-15) and prune the rest. Pairs with merkle-tree, write-ahead-log, bloom-filter, lru-cache, clone-check and diff-patch.
---

# content-store

A content-addressed store names every blob by the sha256 of its bytes. That one rule gives three things for free: the same download stored twice takes the space of one, a name can never point at different content than it was given, and any damage is caught the moment the blob is read (the bytes no longer hash to their name). Human-friendly names live in small ref files that point at a hash, so "prices-latest" can move to a new snapshot atomically while old snapshots stay addressable until gc removes the ones nothing points at.

## The tool (ships with this skill)

`cas.py` - pure stdlib, selftest 7/7:

```
from cas import Store, IntegrityError
s = Store("cache_store")              # creates objects/ refs/ tmp/
h = s.put(raw_bytes)                  # -> 64-hex sha256; str/None -> TypeError
h = s.put_file("download.csv")        # streamed in 1 MiB chunks
data = s.get(h)                       # re-hashed on read; IntegrityError on mismatch; malformed hash -> ValueError
n, bad = s.verify_all()               # [(name, reason)] for rotted or stray files
s.set_ref("prices-2026-10-15", h)     # atomic; refuses a hash not in the store
s.get_ref("prices-2026-10-15"); s.refs()
dead = s.gc(dry_run=True)             # list unreachable; gc(dry_run=False) deletes them
python cas.py --selftest
python cas.py --root DIR put FILE | get HASH OUT | verify | ref NAME [HASH] | refs | gc [--dry-run]
```

- Hashes must be 64 lowercase hex; ref names are `[A-Za-z0-9._-]`, so `../x` cannot escape the store.
- `stats` counts puts, dedup hits and blobs actually written.
- `fsync=True` on put/put_file flushes the blob before it is renamed into place; refs fsync by default.

## Uses and limits

Use it to cache API downloads and data snapshots so a result can cite the exact bytes (record the hash next to the result), to dedup repeated pulls, and to detect a silently corrupted cache. Limits: refs point at blobs directly - there are no tree/manifest objects, so to pin a set of files store a small JSON manifest blob listing their hashes and ref that (gc will NOT follow it; ref each member or extend gc); `get` loads the whole blob into memory; no locking, so run gc only when no other process is writing; sha256 proves integrity, not authorship.
