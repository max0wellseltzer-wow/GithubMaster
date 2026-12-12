---
name: merkle-tree
description: Build a sha256 Merkle tree over a list of data blocks to get one root fingerprint, prove a single block belongs to the dataset with a log2(n)-hash inclusion proof, verify that proof against the root, and diff two trees to find exactly which blocks changed in O(log n) comparisons per change. Use this whenever Max wants to prove a record/file/row is part of a dataset without shipping the whole dataset, fingerprint or tamper-evidence a data snapshot, check whether two copies of a dataset (cache vs source, PC vs cloud, yesterday vs today) differ and where, sync only the changed chunks, audit that history was not rewritten, or asks about hash trees, inclusion proofs, "which blocks changed", or "prove this row was in the file". Pairs with sediment, clone-check, bloom-filter.
---

# merkle-tree

A Merkle tree hashes every data block into a leaf, then hashes pairs upward until one root remains. The root fingerprints the whole dataset; a short list of sibling hashes (the proof) lets anyone holding only the root confirm one block is in it; and comparing two trees from the top down walks only into subtrees that differ, so a changed block is found in a handful of comparisons instead of a full scan.

## The tool (ships with this skill)

`merkle.py` - pure stdlib, selftest 10/10:

```
from merkle import MerkleTree, verify_proof
t = MerkleTree(blocks); root = t.root                       # blocks: list of bytes
verify_proof(blocks[i], i, t.n, t.proof(i), root)           # -> True; any tamper -> False
MerkleTree(old).diff(MerkleTree(new), stats)                # -> sorted changed indices
python merkle.py --selftest   # 1 change in 1024 blocks located in 21 comparisons; 167/167 proofs verify
```

- Domain separation: leaf = sha256(0x00 || data), node = sha256(0x01 || left || right), so an internal node cannot be posed as a leaf.
- Odd counts: the lone last node is PROMOTED unchanged (not duplicated), so [a,b,c] and [a,b,c,c] have different roots.
- `verify_proof` re-derives the proof shape from (index, n) and rejects wrong length, wrong side flags, wrong index or wrong root.

## Uses and limits

Use it to fingerprint a data snapshot, prove a row was in a published file, or find which chunks of two same-length copies diverged (cache vs source, two machines). Caveat: `diff` needs the same block count and aligned blocks - an insertion shifts every later block, so chunk by stable keys (e.g. one block per date) rather than by position. Unlike clone-check (are two things identical?) it says where they differ and can prove membership; unlike bloom-filter it is exact and cryptographic, not probabilistic.
