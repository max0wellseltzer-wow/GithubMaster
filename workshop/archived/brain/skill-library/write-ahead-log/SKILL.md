---
name: write-ahead-log
description: Keep crash-safe state in an append-only write-ahead log - every record carries a sequence number and a CRC32, appends can fsync, replay stops cleanly at a torn or corrupted tail (reporting how many good records and the byte where corruption starts), refuses mid-log corruption unless told to skip, detects sequence gaps, compacts into a checksummed snapshot plus a fresh log, and re-applies idempotently by sequence number. Use this whenever Max builds a long job, poller, paper-trade ledger, scheduler or anything that must survive a crash, kill, reboot or power cut without losing or double-counting events, asks "what if it dies mid-write?", "how do I resume where it stopped?", or wants an audit trail he can replay into state. Pairs with long-job, chain-the-queue, ratchet, conserve-check, content-store and merkle-tree.
---

# write-ahead-log

Write the event down before acting on it, one line per event, each line stamped with its sequence number and a checksum. After a crash you replay the log: every good record comes back in order, a half-written last line is spotted and cut off, and real damage in the middle is refused instead of silently skipped. State is rebuilt by folding the records; compaction folds them into a snapshot so the log stays short, and sequence numbers make the fold idempotent (a record is never applied twice, even if the crash hit in the middle of compaction).

## The tool (ships with this skill)

`wal.py` - pure stdlib, selftest 8/8:

```
from wal import WAL, replay, recover, CorruptionError, SequenceGapError
w = WAL("fills.log", fsync=True)        # opening repairs a torn tail, finds next seq
seq = w.append({"sym": "BTC", "qty": 0.1, "px": 61234.5})   # non-JSON / NaN -> TypeError/ValueError, nothing written
res = replay("fills.log")               # res.records [(seq, data)], res.good, res.corrupt_at, res.tail_bad, res.gaps
state, last_seq, res = recover("fills.log", apply_fn, init_state)   # snapshot + records with seq > snapshot
w.compact(state)                        # fills.log.snap (atomic), then empty log
python wal.py --selftest
python wal.py replay LOG [--skip-corrupt] [--allow-gaps]   # records to stdout, summary to stderr
python wal.py append LOG '{"k": 1}' [--fsync]
python wal.py repair LOG
```

- Line format `seq<TAB>crc32<TAB>canonical-json`; the CRC covers seq and payload, so a flipped digit in either is caught.
- Tail vs middle: bad records with no good record after them are a tail (clean stop, `tail_bad=True`, `torn=True` if the last line had no newline); a bad record followed by good ones raises `CorruptionError` unless `skip_corrupt=True` (skipped lines listed in `res.skipped`).
- `allow_gaps=False` (default) raises `SequenceGapError`; gaps are always listed in `res.gaps`.
- `fsync=True` costs a disk flush per append - use it for money/ledger events, skip it for high-rate telemetry.
- `WAL(path, repair=False)` refuses to open a log with a bad tail instead of truncating it.

## Uses and limits

Use it for paper-trade ledgers, poller checkpoints ("last id processed"), long-job progress and any state you would hate to rebuild by hand. Limits: one writer per log (no locking - put the pen/lock outside); the whole log is read into memory on replay, so compact before it reaches hundreds of MB; CRC32 catches accidents (bit-rot, torn writes), not a deliberate forger - pair with merkle-tree or a sha256 content-store blob for tamper evidence; apply_fn must be deterministic and must not do side effects you cannot repeat.
