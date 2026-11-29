---
name: backup-witness
description: Use old backup snapshots as an independent notary for append-only records - re-hash every backed-up file against its snapshot MANIFEST (INTACT / CORRUPT / ABSENT), prove each live append-only file still BEGINS with the backed-up bytes (PREFIX_OK +N bytes, or DIVERGES at the exact byte, SHRUNK, GONE), and check that each older snapshot is a prefix of the newer one. Catches a chain that was rewritten and then re-hashed, which the chain's own hash check cannot see. Use this whenever Max asks whether the backups are any good, after a merge or repair touched a chain, before trusting a record that "verifies", or on a schedule beside the backup job. Pairs with chain-fork-guard, content-store and live-root-pollution-guard.
---
# backup-witness

## The problem
A hash chain proves it is self-consistent, not that it is the same history it was yesterday: rewrite a line and
recompute every later hash and `read_verified` is happy. A backup taken before the rewrite is a second witness that
the chain cannot edit. The idea was run once by hand (rescued 2026-10-16 from scratch e4e41a0f/study_backups.py,
hard-coded to C:\Autotrade and F:\AutotradeBackup, one loop, no tests). This skill is that study made generic,
streamed, tested and with snapshot-to-snapshot ordering added.

## Procedure
1. Point it at the backup root (one folder per snapshot, each with MANIFEST.json = {relative path: sha256}) and
   at the live root.
2. Name which files are append-only (`--append-only "*.chain.jsonl"`, repeatable; default *.jsonl, *.log, *.md,
   *.txt). Other files only get SAME / CHANGED.
3. Read the rows. CORRUPT = the backup itself rotted (re-take it). DIVERGES at byte N = the live record was
   rewritten at N - find who and when before anything else lands. SHRUNK = truncated. ORDER_BREAK = two backups
   disagree about history. Exit 1 on any of these.
4. Report the bad rows verbatim; never "fix" a chain by editing it (chain-fork-guard rules apply).

## Tool
```
python backup_witness.py F:\Backups C:\Autotrade --append-only "*.chain.jsonl" [--manifest MANIFEST.json] [--json]
  INTACT  2026-10-01/a.jsonl: live PREFIX_OK (+4 bytes since)
  INTACT  2026-10-01/b.jsonl: live DIVERGES at byte 2
  INTACT  2026-10-05/b.jsonl: live PREFIX_OK (+2 bytes since)  ORDER_BREAK vs previous snapshot
  CORRUPT 2026-10-05/e.jsonl: live GONE
  N file-snapshot rows, K with a problem
python backup_witness.py --selftest      # 14 PASS lines, SELFTEST OK
```
Streams in 1 MiB chunks (big chains are fine on the 3.9 GB machine). Read-only.

## Proof
Selftest 14/14. Planted bugs: round 1 planted 9, caught 6 - two misses were equivalent mutants (redundant
conditions, removed from the code) and one was a real gap (a CORRUPT snapshot was used as the order baseline; test
added). Final round planted 8, caught 8.

## Provenance
skill-foundry dry run 2026-10-16: `backup-witness: PASSES ALL GATES (dry run - nothing created)` (top finder hit
content-store norm 0.23). Source [REAL: e4e41a0f/study_backups.py]; the weekly verified backup to another drive is
D37 in C:\Autotrade\DECISIONS.md (F: was not mounted on 2026-10-16, so no real run yet).

Pairs with chain-fork-guard, content-store, merkle-tree, live-root-pollution-guard, uncommitted-record-sentinel.
