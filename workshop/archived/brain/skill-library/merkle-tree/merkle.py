"""Merkle tree over a list of data blocks (sha256) - prove one block belongs to a dataset, and find changed blocks fast.

A Merkle tree hashes every block into a leaf, then hashes pairs of nodes upward until one root hash
remains; the root fingerprints the whole dataset. An inclusion proof for block i is the list of
sibling hashes on the path to the root (log2 n hashes), so anyone holding only the root can check
that one block is part of the dataset without seeing the rest. Two trees over the same number of
blocks can be diffed top-down, descending only into subtrees whose hashes differ, which locates
each changed block in O(log n) comparisons. Domain separation: leaves are sha256(0x00 || data) and
internal nodes are sha256(0x01 || left || right), so an internal node can never be passed off as a
leaf (second-preimage trick). Odd counts: a lone last node is PROMOTED unchanged to the next level
(not duplicated), which avoids the duplicate-last-node ambiguity where [a,b,c] and [a,b,c,c] share
a root (the Bitcoin CVE-2012-2459 shape).

Usage:
    from merkle import MerkleTree, verify_proof
    t = MerkleTree([b"a", b"b", b"c"]); root = t.root
    proof = t.proof(2); verify_proof(b"c", 2, 3, proof, root)   # (block, index, n_blocks, proof, root) -> True
    t.diff(MerkleTree([b"a", b"X", b"c"]))                    # -> [1]
    python merkle.py --selftest
"""
import hashlib
import random
import sys

LEAF = b"\x00"
NODE = b"\x01"


def hash_leaf(data):
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("blocks must be bytes")
    return hashlib.sha256(LEAF + bytes(data)).digest()


def hash_node(left, right):
    return hashlib.sha256(NODE + left + right).digest()


class MerkleTree:
    """levels[0] = leaf hashes, levels[-1] = [root]. Lone last node is promoted."""

    def __init__(self, blocks):
        blocks = list(blocks)
        if not blocks:
            raise ValueError("need at least one block")
        level = [hash_leaf(b) for b in blocks]
        self.levels = [level]
        while len(level) > 1:
            nxt = [hash_node(level[i], level[i + 1]) for i in range(0, len(level) - 1, 2)]
            if len(level) % 2:
                nxt.append(level[-1])  # promote, do not duplicate
            self.levels.append(nxt)
            level = nxt
        self.n = len(blocks)

    @property
    def root(self):
        return self.levels[-1][0]

    def proof(self, i):
        """List of (sibling_hash, sibling_is_left) from leaf to root; promoted levels contribute nothing."""
        if not 0 <= i < self.n:
            raise IndexError("block index out of range")
        out = []
        for level in self.levels[:-1]:
            sib = i ^ 1
            if sib < len(level):
                out.append((level[sib], sib < i))
            i //= 2
        return out

    def diff(self, other, stats=None):
        """Indices of leaves that differ (same block count required). stats['comparisons'] counts hash compares."""
        if self.n != other.n:
            raise ValueError("diff needs trees with the same block count (%d vs %d)" % (self.n, other.n))
        comps = [0]
        changed = []

        def walk(depth, j):
            comps[0] += 1
            if self.levels[depth][j] == other.levels[depth][j]:
                return
            if depth == 0:
                changed.append(j)
                return
            below = self.levels[depth - 1]
            walk(depth - 1, 2 * j)
            if 2 * j + 1 < len(below):
                walk(depth - 1, 2 * j + 1)

        walk(len(self.levels) - 1, 0)
        if stats is not None:
            stats["comparisons"] = comps[0]
        return sorted(changed)


def verify_proof(block, index, n, proof, root):
    """True iff block at position index (of n blocks) hashes up through proof to root.
    The expected shape (which levels have a sibling, and on which side) is re-derived from (index, n);
    a proof of the wrong length or with a wrong side flag is rejected before hashing."""
    if not (isinstance(n, int) and n >= 1 and isinstance(index, int) and 0 <= index < n):
        return False
    h = hash_leaf(block)
    i, width, k = index, n, 0
    while width > 1:
        sib = i ^ 1
        if sib < width:
            if k >= len(proof):
                return False
            sib_hash, sib_is_left = proof[k]
            if sib_is_left != (sib < i):
                return False
            h = hash_node(sib_hash, h) if sib_is_left else hash_node(h, sib_hash)
            k += 1
        i //= 2
        width = (width + 1) // 2
    return k == len(proof) and h == root


def _selftest():
    rng = random.Random(7)
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    # brute-force reference root (independent recursive definition)
    def ref_root(hashes):
        if len(hashes) == 1:
            return hashes[0]
        nxt = [hash_node(hashes[i], hashes[i + 1]) for i in range(0, len(hashes) - 1, 2)]
        if len(hashes) % 2:
            nxt.append(hashes[-1])
        return ref_root(nxt)

    ok = True
    for n in range(1, 40):
        blocks = [bytes([rng.randrange(256) for _ in range(8)]) for _ in range(n)]
        if MerkleTree(blocks).root != ref_root([hashlib.sha256(b"\x00" + b).digest() for b in blocks]):
            ok = False
    check("root matches independent reference for n=1..39 (odd counts promoted)", ok)

    ok = True
    total = 0
    for n in (1, 2, 3, 5, 7, 16, 33, 100):
        blocks = [("blk%d" % k).encode() for k in range(n)]
        t = MerkleTree(blocks)
        for i in range(n):
            total += 1
            ok &= verify_proof(blocks[i], i, t.n, t.proof(i), t.root)
    check("every block's proof verifies (%d proofs over 8 sizes)" % total, ok)

    blocks = [("row%d" % k).encode() for k in range(37)]
    t = MerkleTree(blocks)
    bad = 0
    for i in range(37):
        bad += verify_proof(blocks[i] + b"!", i, t.n, t.proof(i), t.root)
    check("tampered block fails verification for all 37 indices", bad == 0)

    bad = 0
    for i in range(37):
        p = t.proof(i)
        for k in range(len(p)):
            q = list(p)
            sib = bytearray(q[k][0]); sib[0] ^= 1
            q[k] = (bytes(sib), q[k][1])
            bad += verify_proof(blocks[i], i, t.n, q, t.root)
            q = list(p); q[k] = (p[k][0], not p[k][1])
            bad += verify_proof(blocks[i], i, t.n, q, t.root)
        if len(p) > 0:
            bad += verify_proof(blocks[i], i, t.n, p[:-1], t.root)
        bad += verify_proof(blocks[i], i, t.n, p + [(t.root, False)], t.root)
        bad += verify_proof(blocks[i], (i + 1) % 37, t.n, p, t.root)
        bad += verify_proof(blocks[i], i, t.n, p, t.levels[0][i])  # wrong root
    check("tampered proof (flipped hash bit, flipped side, truncated, extended, wrong index, wrong root) all rejected",
          bad == 0)

    # second-preimage: present an internal node's children as a 'leaf' one level up -> must fail
    t4 = MerkleTree([b"a", b"b", b"c", b"d"])
    fake = t4.levels[0][0] + t4.levels[0][1]  # preimage of internal node (minus prefix)
    fake_proof = [(t4.levels[1][1], False)]
    check("domain separation: internal node posed as leaf is rejected",
          not verify_proof(fake, 0, 2, fake_proof, t4.root)
          and hash_node(t4.levels[0][0], t4.levels[0][1]) == t4.levels[1][0])

    check("promote not duplicate: root([a,b,c]) != root([a,b,c,c])",
          MerkleTree([b"a", b"b", b"c"]).root != MerkleTree([b"a", b"b", b"c", b"c"]).root)

    ok = True
    worst_ratio = 0.0
    for trial in range(30):
        n = rng.randrange(1, 300)
        a = [bytes([rng.randrange(256) for _ in range(6)]) for _ in range(n)]
        b = list(a)
        k = rng.randrange(0, min(n, 6) + 1)
        idx = sorted(rng.sample(range(n), k))
        for i in idx:
            b[i] = b[i] + b"*"
        st = {}
        got = MerkleTree(a).diff(MerkleTree(b), st)
        brute = [i for i in range(n) if a[i] != b[i]]
        ok &= got == brute
    check("diff equals brute-force changed indices on 30 random trials", ok)

    n = 1024
    a = [str(i).encode() for i in range(n)]
    b = list(a); b[613] = b"changed"
    st = {}
    got = MerkleTree(a).diff(MerkleTree(b), st)
    check("1 change in 1024 blocks located in %d comparisons (<= 2*log2(n)+1 = 21)" % st["comparisons"],
          got == [613] and st["comparisons"] <= 21)

    st = {}
    same = MerkleTree(a).diff(MerkleTree(list(a)), st)
    check("identical trees: diff empty after 1 comparison", same == [] and st["comparisons"] == 1)

    caught = 0
    for fn in (lambda: MerkleTree([]), lambda: MerkleTree(a).proof(n), lambda: MerkleTree(a).diff(MerkleTree(a[:-1])),
               lambda: MerkleTree(["str"])):
        try:
            fn()
        except (ValueError, IndexError, TypeError):
            caught += 1
    check("bad inputs rejected (empty, out-of-range proof, size-mismatch diff, non-bytes block)", caught == 4)

    print("%d/%d checks passed" % (sum(results), len(results)))
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
