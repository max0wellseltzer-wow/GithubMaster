---
name: db-replication-ledger
description: Check copies of a keyed, versioned truth store (JSONL rows with key, integer version and timestamp - a primary plus replicas on other machines or sessions) key by key - SAME, LAGGING (behind by n versions and s seconds), CONFLICT (same version, different payload), AHEAD (a version the primary never had - a write went to the wrong copy), MISSING, ORPHAN, and SELF-CONFLICT inside one file - with a lag policy giving each replica FRESH, STALE or DIVERGED, and a quorum read that returns the payload a majority of copies hold for one key. Use this whenever the settlement-truth store or any keyed ledger exists on more than one machine or session, Max asks "are the copies in sync?", "which copy is right?", before reading truth from a non-primary copy, or after a cloud session wrote its own copy. Pairs with uncommitted-record-sentinel, backup-witness, chain-fork-guard and research-spine.
---

# db-replication-ledger

Catalogue name: `db-replication-ledger` (#94; #90 in the 2026-10-13 doc, "the truth store x read-replicas, with a lag/conflict policy").

## The problem

CATALOG_JUDGED.md row 94 (2026-10-16) is UNBUILT. The research spine of 2026-10-13 created a settlement-truth store, and since then cloud and PC sessions each keep copies. uncommitted-record-sentinel compares lines on disk against git, and backup-witness checks byte prefixes. Neither works at the level of keys and versions. A replica can hold a corrected settlement under the same version number (a CONFLICT), or a write that never reached the primary (AHEAD). Both are invisible to a line diff once rows are re-sorted.

## Procedure

1. Name the primary first, then the replicas: `python replica_ledger.py truth.jsonl cloud_copy.jsonl branch_copy.jsonl --key market_id --version v --ts settled_at`.
2. Set the policy: `--max-lag-versions 0 --max-lag-seconds 3600`. A replica is STALE when it misses a key, or when its worst lag exceeds both limits.
3. DIVERGED replicas are not read until every CONFLICT and AHEAD row is resolved. For a disputed key, `--quorum KEY` shows what the majority of copies hold.

## Tool

```
python replica_ledger.py PRIMARY REPLICA ... [--key id] [--version v] [--ts ts] [--max-lag-versions 0] [--max-lag-seconds 3600] [--quorum KEY] [--json]
python replica_ledger.py --selftest
```
Output: `cloud.jsonl: STALE (worst lag 1 versions, 7200.0 s)`, then `   LAGGING   a {'versions': 1, 'seconds': 7200.0}`. Exit codes: 0 all FRESH, 1 STALE, 2 DIVERGED.

Selftest: 12 checks (identical copy FRESH, LAGGING with versions and seconds, STALE beyond 1 h, FRESH within 3 h, CONFLICT means DIVERGED, AHEAD, a v1 replica behind a snapshot v2 primary is LAGGING not AHEAD, MISSING, SELF-CONFLICT, QUORUM 2 of 3, ISO time, CRLF JSONL). **Planted 1, caught 1.** Treating any same-version payload as SAME failed the CONFLICT check.

Version order tells BEHIND from AHEAD: a replica version above the primary's is AHEAD; a lower one is LAGGING even when the primary file is a snapshot that no longer holds that old version (fixed after the 2026-10-24 survey, which saw v1 called AHEAD of v2).

## Limits

Versions must be integers that only rise. Payload comparison is exact JSON with keys sorted, so a float written 0.1 against 0.10000000001 is a CONFLICT. Lag seconds need a timestamp column.

Pairs with uncommitted-record-sentinel, backup-witness, chain-fork-guard and research-spine.

## Provenance

`skill-foundry dry run 2026-10-16: db-replication-ledger: PASSES ALL GATES`. Finder top hit: receipt-report, norm 0.23.
