---
name: shibboleth
description: Challenge-response spot check that another machine, session or cloud copy really holds the same file you do, without shipping the file - the verifier draws k random byte ranges and a fresh nonce, the holder answers sha256(nonce + bytes) per range from their copy, the verifier recomputes from its own and gets PASS k/k or FAIL naming the byte ranges that differ (plus any size mismatch); old answers cannot pass a new nonce, and the tool states the escape odds (1-f)^k and the ranges needed for a chosen power. Use this whenever Max asks whether the cloud session, the other PC session or a backup has the same cache, dataset, model file or chain as ours, when a peer claims "I have the same data" and the file is too big to send or hash-compare in full, or before trusting results computed on someone else's copy. Pairs with merkle-tree and backup-witness.
---
# shibboleth

## The pitch [IMAGINED]
Judges 12:6: the guards at the Jordan made every traveller say "shibboleth", because only the real Gileadites could
pronounce it. A session that says it ran on "the same cache" can be asked to pronounce a few random pieces of it.

## The mechanism [REAL]
Proof of possession by random spot checks: choose k block-aligned ranges (plus the tail block, so truncation shows),
salt each with a fresh 128-bit nonce so answers cannot be precomputed, copied from a manifest or replayed, compare
digests and sizes. Detection power is exact for equal-size blocks: a copy that differs in a fraction f of blocks
escapes with probability (1-f)^k; k-for inverts it (1% of blocks at 99% power needs 459 ranges - real output).
Closest live skills: merkle-tree needs both sides to hash everything and exchange a tree; backup-witness compares
whole files against a manifest; fugue-verifier compares numbers. None verifies a remote copy from a few probes.
Where it applies: cloud and PC sessions both run on caches and chains (the cloud pack C1-C10 on issue #41), and
"same data" is assumed, never checked.

## Procedure
1. Verifier: `challenge` from its own copy (sizes come from it), sends ch.json. Keep the nonce fresh each time.
2. Holder: `respond` with their copy, sends ans.json back (a few KB regardless of file size).
3. Verifier: `check`. FAIL names the differing ranges - narrow down there (diff-patch, merkle-tree) instead of
   copying the whole file. PASS with k ranges means: a copy differing in 5% of blocks would have been caught with
   probability 1 - 0.95^k.
4. Size the check with `k-for` when the stake is high.

## The tool
```
python shib.py challenge big_cache.parquet --k 24 --len 4096 --out ch.json
python shib.py respond ch.json their_copy.parquet --out ans.json
python shib.py check ch.json ans.json big_cache.parquet
python shib.py k-for 0.01 --power 0.99
459 ranges catch a copy differing in 1.00% of blocks with probability 99%
python shib.py --selftest
```
check exits 1 on FAIL. A change smaller than a block in a block nobody sampled escapes - that is what the odds
describe.

## Proof
Selftest 12/12: identical copy passes; a copy with half its blocks altered fails and the failing ranges are exactly
altered blocks; truncation fails; a size mismatch fails even when no sampled range differs; answers to an old nonce
fail a new challenge; a fixed seed repeats, fresh challenges differ; the tail block is included; (1-f)^k; k-for 1% at
99% = 459; 300 simulated 3-range checks of a half-altered copy escape about 1/8 of the time.
Planted 5, caught 5 (nonce dropped, size not compared, tail block dropped, floor instead of ceil, first-k blocks
instead of random).

## Pairs with
merkle-tree, backup-witness, content-store, lot-acceptance (the same arithmetic for claims), peer-verify.

## Provenance
- skill-foundry dry run 2026-10-16: `shibboleth: PASSES ALL GATES` (finder top hit escape-proof norm 0.16 vs 0.6; metaphor BUILD; no collision).
- OUT THERE extra (biblical linguistics and cryptographic proof of retrievability), built for the N2 claims group.
