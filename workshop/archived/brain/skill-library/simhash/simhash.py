"""simhash.py - 64-bit SimHash fingerprints, Hamming distance, and a block index for
near-duplicate lookup.

Text -> lowercase word tokens -> word k-shingles (default k=3) weighted by count ->
each shingle hashed to 64 bits with hashlib.blake2b (stable across runs and machines,
unlike Python's salted hash()) -> per-bit weighted vote -> one 64-bit int.
Similar texts get fingerprints a few bits apart; unrelated texts differ in ~32 bits.

    from simhash import simhash, hamming, SimHashIndex
    fa = simhash(text_a); fb = simhash(text_b)
    hamming(fa, fb)                       # 0..64; <= ~6 means near-duplicate for long texts
    idx = SimHashIndex(max_distance=6)    # pigeonhole: 7 blocks, exact recall up to 6 bits
    idx.add("doc1", fa); idx.query(fb)    # [(distance, key), ...] verified <= max_distance

    python simhash.py --selftest
"""
import hashlib
import os
import random
import re
import subprocess
import sys
from collections import Counter

BITS = 64
_MASK = (1 << BITS) - 1
_TOKEN = re.compile(r"\w+", re.UNICODE)


def tokens(text):
    return _TOKEN.findall(text.lower())


def features(text, k=3):
    """Counter of word k-shingles. Texts shorter than k words become one shingle."""
    if not isinstance(text, str):
        raise TypeError(f"text must be str, got {type(text).__name__}")
    if k < 1:
        raise ValueError("k must be >= 1")
    toks = tokens(text)
    if not toks:
        raise ValueError("empty text (no word tokens) has no SimHash fingerprint")
    if len(toks) < k:
        return Counter([" ".join(toks)])
    return Counter(" ".join(toks[i:i + k]) for i in range(len(toks) - k + 1))


def hash64(s):
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "big")


def simhash_features(weighted):
    """SimHash of a {feature: weight} mapping (use this for custom features/weights)."""
    if not weighted:
        raise ValueError("no features")
    v = [0] * BITS
    for f, w in weighted.items():
        h = hash64(f)
        for b in range(BITS):
            v[b] += w if (h >> b) & 1 else -w
    out = 0
    for b in range(BITS):
        if v[b] > 0:
            out |= 1 << b
    return out


def simhash(text, k=3):
    return simhash_features(features(text, k))


def hamming(a, b):
    return bin((a ^ b) & _MASK).count("1")


class SimHashIndex:
    """Near-duplicate lookup. Splits the 64 bits into max_distance+1 blocks; by pigeonhole any
    fingerprint within max_distance bits matches at least one block exactly, so recall is exact.
    Candidates are then verified by true Hamming distance, so nothing farther is returned."""

    def __init__(self, max_distance=6):
        if not 0 <= max_distance < BITS:
            raise ValueError("max_distance must be in 0..63")
        self.max_distance = max_distance
        nb = max_distance + 1
        edges = [round(i * BITS / nb) for i in range(nb + 1)]
        self._blocks = [(edges[i], ((1 << (edges[i + 1] - edges[i])) - 1)) for i in range(nb)]
        self._tables = [dict() for _ in range(nb)]
        self._fp = {}
        self.last_candidates = 0

    def _keys(self, fp):
        return [(fp >> shift) & mask for shift, mask in self._blocks]

    def add(self, key, fp):
        self._fp[key] = fp
        for t, bk in zip(self._tables, self._keys(fp)):
            t.setdefault(bk, []).append(key)

    def query(self, fp, max_distance=None):
        """[(distance, key)] sorted, all with distance <= max_distance (<= index setting)."""
        md = self.max_distance if max_distance is None else min(max_distance, self.max_distance)
        cand = set()
        for t, bk in zip(self._tables, self._keys(fp)):
            cand.update(t.get(bk, ()))
        self.last_candidates = len(cand)
        hits = [(hamming(fp, self._fp[c]), c) for c in cand]
        return sorted((d, c) for d, c in hits if d <= md)

    def __len__(self):
        return len(self._fp)


# ----------------------------------------------------------------------------- selftest

_GOLDEN_TEXT = "The quick brown fox jumps over the lazy dog near the riverbank at dawn"
_GOLDEN_FP = 0x773526617C542671  # recorded 2026-10-15; changes only if the algorithm changes


def _vocab(rng, n=3000):
    letters = "abcdefghijklmnopqrstuvwxyz"
    return ["".join(rng.choice(letters) for _ in range(rng.randrange(3, 9))) for _ in range(n)]


def _doc(rng, vocab, n):
    return [rng.choice(vocab) for _ in range(n)]


def _selftest():
    results = []

    def check(name, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + name)

    rng = random.Random(2026)
    vocab = _vocab(rng)

    # 1. identical text -> distance 0 (also case/punctuation-insensitive)
    base = _doc(rng, vocab, 400)
    t = " ".join(base)
    check("identical_text_distance_0",
          hamming(simhash(t), simhash(t)) == 0 and hamming(simhash(t), simhash(t.upper() + " !!")) == 0)

    # 2. one-word edit on a long (400-word) text -> small distance
    fp0 = simhash(t)
    ds = []
    for _ in range(30):
        w = list(base)
        w[rng.randrange(len(w))] = rng.choice(vocab)
        ds.append(hamming(fp0, simhash(" ".join(w))))
    avg_edit = sum(ds) / len(ds)
    check(f"one_word_edit_small (400 words, 30 edits: mean {avg_edit:.2f}, max {max(ds)} bits)",
          avg_edit <= 6 and max(ds) <= 10)

    # 3. unrelated texts ~32 bits apart
    fps = [simhash(" ".join(_doc(rng, vocab, 200))) for _ in range(60)]
    pd = [hamming(fps[i], fps[j]) for i in range(len(fps)) for j in range(i + 1, len(fps))]
    avg_un = sum(pd) / len(pd)
    check(f"unrelated_about_32 ({len(pd)} pairs: mean {avg_un:.2f}, min {min(pd)} bits)",
          29 <= avg_un <= 35 and min(pd) > 10)

    # 4. index finds a planted near-duplicate among 500 random docs and returns no far ones
    idx = SimHashIndex(max_distance=6)
    corpus = {}
    for i in range(500):
        words = _doc(rng, vocab, 300)
        corpus[f"d{i}"] = words
        idx.add(f"d{i}", simhash(" ".join(words)))
    target = list(corpus["d137"])
    target[42] = "zzplanted"
    target.insert(200, "extraword")
    qfp = simhash(" ".join(target))
    hits = idx.query(qfp)
    brute_close = sorted((hamming(qfp, idx._fp[k]), k) for k in corpus if hamming(qfp, idx._fp[k]) <= 6)
    check(f"index_finds_planted_dup (hits={hits}, candidates {idx.last_candidates}/500)",
          [k for _, k in hits] == ["d137"] and hits == brute_close and all(d <= 6 for d, _ in hits))

    # 5. index recall exact vs brute force over random fingerprints near a query
    ok = True
    small = SimHashIndex(max_distance=4)
    pool = {}
    q = rng.getrandbits(64)
    for i in range(400):
        fp = q
        for b in rng.sample(range(64), rng.randrange(0, 12)):
            fp ^= 1 << b
        pool[i] = fp
        small.add(i, fp)
    ok = small.query(q) == sorted((hamming(q, f), k) for k, f in pool.items() if hamming(q, f) <= 4)
    check(f"index_recall_exact_vs_bruteforce ({len(small.query(q))} within 4 bits of 400)", ok)

    # 6. stable across runs: same fingerprint under different PYTHONHASHSEED subprocesses
    here = os.path.dirname(os.path.abspath(__file__))
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import simhash; "
            "print(simhash.simhash(sys.argv[2]))")
    outs = set()
    for seed in ("1", "987"):
        env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, "-c", code, here, _GOLDEN_TEXT],
                           capture_output=True, text=True, env=env, timeout=60)
        outs.add(r.stdout.strip())
    local = str(simhash(_GOLDEN_TEXT))
    check(f"stable_across_runs (fp={int(local):016x}, 2 hash seeds + golden)",
          outs == {local} and int(local) == _GOLDEN_FP)

    # 7. planted bad input: empty / whitespace / punctuation-only / non-str rejected explicitly
    rejected = 0
    for bad in ("", "   \n\t", "!!! ... ???", None):
        try:
            simhash(bad)
        except (ValueError, TypeError):
            rejected += 1
    check(f"rejects_empty_text ({rejected}/4 rejected)", rejected == 4)

    # 8. short text (< k words) still works; hamming symmetric and bounded
    a, b = simhash("hello"), simhash("hello world")
    check("short_text_and_hamming_props",
          hamming(a, b) == hamming(b, a) and 0 <= hamming(a, b) <= 64 and hamming(0, _MASK) == 64)

    print(f"{sum(results)}/{len(results)} checks passed")
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
