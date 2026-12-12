"""MinHash signatures and LSH banding for fast Jaccard similarity and near-duplicate finding.

Exact Jaccard similarity |A&B|/|A|B| needs both full sets; comparing every pair
of N items costs O(N^2) set operations. MinHash compresses each set into a short
signature (the minimum of num_perm independent hash permutations) such that the
fraction of matching signature slots is an unbiased estimate of Jaccard
similarity (std ~ sqrt(J(1-J)/num_perm)). LSH banding then splits each
signature into `bands` bands of `rows` slots and only pairs that collide in at
least one band become candidates - pairs with J above roughly
(1/bands)^(1/rows) are likely caught, dissimilar pairs rarely are. Use it to
dedupe near-identical texts, headlines, symbol lists or token sets at scale.

Usage:
    from minhash import shingles, signature, jaccard_estimate, exact_jaccard, lsh_candidates
    sa = signature(shingles("the quick brown fox", 3), num_perm=128, seed=1)
    sb = signature(shingles("the quick brown fax", 3), num_perm=128, seed=1)
    jaccard_estimate(sa, sb)
    lsh_candidates({"a": sa, "b": sb}, bands=32, rows=4)   # {("a", "b")} if similar
    python minhash.py --selftest
"""
import hashlib
import random
import sys
from collections import defaultdict

_P = (1 << 61) - 1  # Mersenne prime for universal hashing
_MAX = (1 << 61) - 1


def shingles(text, k=5):
    """Set of character k-grams of text (whole text if shorter than k)."""
    if k < 1:
        raise ValueError("k must be >= 1")
    if len(text) <= k:
        return {text}
    return {text[i:i + k] for i in range(len(text) - k + 1)}


def _base_hash(x):
    if isinstance(x, bytes):
        data = b"b:" + x
    elif isinstance(x, str):
        data = b"s:" + x.encode("utf-8")
    else:
        data = b"r:" + repr(x).encode("utf-8")
    return int.from_bytes(hashlib.sha256(data).digest()[:8], "big") % _P


def _perms(num_perm, seed):
    rng = random.Random(seed)
    return [(rng.randrange(1, _P), rng.randrange(0, _P)) for _ in range(num_perm)]


def signature(items, num_perm=128, seed=1):
    """MinHash signature (list of num_perm ints) of a non-empty set."""
    items = set(items)
    if not items:
        raise ValueError("cannot sign an empty set (Jaccard undefined)")
    if num_perm < 1:
        raise ValueError("num_perm must be >= 1")
    hs = [_base_hash(x) for x in items]
    sig = []
    for a, b in _perms(num_perm, seed):
        sig.append(min((a * h + b) % _P for h in hs))
    return sig


def jaccard_estimate(sig_a, sig_b):
    if len(sig_a) != len(sig_b) or not sig_a:
        raise ValueError("signatures must be non-empty and the same length (same num_perm/seed)")
    return sum(1 for x, y in zip(sig_a, sig_b) if x == y) / len(sig_a)


def exact_jaccard(a, b):
    a, b = set(a), set(b)
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def lsh_candidates(signatures_dict, bands, rows):
    """Candidate near-duplicate pairs (sorted key tuples) that share any band bucket."""
    if bands < 1 or rows < 1:
        raise ValueError("bands and rows must be >= 1")
    out = set()
    for key, sig in signatures_dict.items():
        if bands * rows > len(sig):
            raise ValueError("bands*rows=%d exceeds signature length %d of %r"
                             % (bands * rows, len(sig), key))
    for band in range(bands):
        buckets = defaultdict(list)
        lo = band * rows
        for key, sig in signatures_dict.items():
            buckets[tuple(sig[lo:lo + rows])].append(key)
        for members in buckets.values():
            if len(members) > 1:
                ms = sorted(members, key=repr)
                for i in range(len(ms)):
                    for j in range(i + 1, len(ms)):
                        out.add((ms[i], ms[j]))
    return out


def lsh_threshold(bands, rows):
    """Approximate Jaccard at which a pair has ~50% chance to become a candidate."""
    return (1.0 / bands) ** (1.0 / rows)


def _selftest():
    results = []

    def check(desc, ok):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + desc)

    check("shingles('abcde', 3) == {'abc','bcd','cde'}",
          shingles("abcde", 3) == {"abc", "bcd", "cde"})

    rng = random.Random(11)
    universe = list(range(5000))
    num_perm = 256
    worst = 0.0
    pairs = []
    for target_overlap in (0.1, 0.3, 0.5, 0.7, 0.9):
        base = rng.sample(universe, 200)
        keep = int(200 * target_overlap)
        other = base[:keep] + rng.sample([u for u in universe if u not in set(base)], 200 - keep)
        pairs.append((set(base), set(other)))
    for a, b in pairs:
        est = jaccard_estimate(signature(a, num_perm, 3), signature(b, num_perm, 3))
        worst = max(worst, abs(est - exact_jaccard(a, b)))
    check("estimate vs exact_jaccard on 5 pairs (J 0.05..0.82), num_perm=256: max |err| %.3f <= 0.1"
          % worst, worst <= 0.1)

    s = signature({"x", "y", "z"}, 64, 5)
    check("identical sets estimate exactly 1.0",
          jaccard_estimate(s, signature({"z", "y", "x"}, 64, 5)) == 1.0)

    d1 = signature(set(range(0, 300)), 128, 5)
    d2 = signature(set(range(1000, 1300)), 128, 5)
    check("disjoint sets (exact J=0) estimate <= 0.05 (got %.3f)" % jaccard_estimate(d1, d2),
          jaccard_estimate(d1, d2) <= 0.05)

    texts = {
        "orig": "Federal Reserve holds interest rates steady amid inflation concerns",
        "dup": "Federal Reserve holds interest rates steady amid inflation concern",
        "dup2": "The Federal Reserve holds interest rates steady amid inflation concerns",
        "other1": "Bitcoin rallies past resistance as ETF inflows accelerate sharply",
        "other2": "Oil prices slide after OPEC signals higher production next quarter",
        "other3": "Tech earnings beat estimates while guidance disappoints investors",
    }
    sigs = {k: signature(shingles(v.lower(), 4), 128, 9) for k, v in texts.items()}
    cands = lsh_candidates(sigs, bands=32, rows=4)
    want = {("dup", "orig"), ("dup2", "orig"), ("dup", "dup2")}
    bad_pairs = {p for p in cands if any(o in p for o in ("other1", "other2", "other3"))}
    check("LSH(32x4, threshold %.2f) finds all 3 near-dup pairs, 0 pairs with unrelated texts"
          % lsh_threshold(32, 4), want <= cands and not bad_pairs)

    # brute-force agreement: every pair with exact J >= 0.8 must be an LSH candidate
    sh = {k: shingles(v.lower(), 4) for k, v in texts.items()}
    keys = sorted(texts)
    high = {(a, b) for i, a in enumerate(keys) for b in keys[i + 1:]
            if exact_jaccard(sh[a], sh[b]) >= 0.8}
    check("all %d brute-force pairs with exact J>=0.8 are LSH candidates" % len(high),
          high and high <= cands)

    check("deterministic: same set + seed -> same signature; different seed differs",
          signature({"a", "b"}, 32, 1) == signature({"b", "a"}, 32, 1)
          and signature({"a", "b"}, 32, 1) != signature({"a", "b"}, 32, 2))

    bad = 0
    for fn in (lambda: signature(set(), 16), lambda: jaccard_estimate([1, 2], [1]),
               lambda: lsh_candidates(sigs, bands=64, rows=4), lambda: shingles("abc", 0)):
        try:
            fn()
        except ValueError:
            bad += 1
    check("rejects bad cases: empty set, length mismatch, bands*rows>len, k=0 (4/4)", bad == 4)

    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
