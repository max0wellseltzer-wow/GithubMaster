"""Prefix trie for fast autocomplete and prefix lookup over many strings (ticker symbols, names, commands).

A trie stores strings character by character in a tree, so every string sharing a prefix shares a
path; finding everything that starts with "AA" costs one walk of len("AA") steps plus the size of the
answer, instead of scanning the whole list. Each node keeps a count of words below it, so "how many
words start with X" is O(len(X)). Words carry an optional payload and a numeric weight; completions
are ranked by weight (descending) then alphabetically, capped at a limit. Supports exact lookup,
delete (with pruning of dead branches), and longest-common-prefix of the stored set or any list.

Usage:
    from trie import Trie, longest_common_prefix
    t = Trie(); t.insert("AAPL", weight=9, payload={"name": "Apple"}); t.insert("AAL", weight=3)
    t.complete("AA", limit=5)        # -> [("AAPL", 9, {...}), ("AAL", 3, None)]
    t.count_prefix("AA"); t.get("AAPL"); t.delete("AAL"); longest_common_prefix(["flow", "flower"])
    python trie.py --selftest
"""
import heapq
import random
import sys


class _Node:
    __slots__ = ("kids", "end", "weight", "payload", "count")

    def __init__(self):
        self.kids = {}
        self.end = False
        self.weight = 0
        self.payload = None
        self.count = 0  # number of words in this subtree (including this node)


def _check(word):
    if not isinstance(word, str):
        raise TypeError("trie keys must be str, got %s" % type(word).__name__)


class Trie:
    def __init__(self, words=None):
        self.root = _Node()
        for w in words or ():
            self.insert(w)

    def __len__(self):
        return self.root.count

    def __contains__(self, word):
        return self._find(word) is not None and self._find(word).end

    def _find(self, s):
        _check(s)
        node = self.root
        for ch in s:
            node = node.kids.get(ch)
            if node is None:
                return None
        return node

    def insert(self, word, weight=0, payload=None):
        """Insert or update. Re-inserting an existing word replaces weight/payload; count unchanged."""
        _check(word)
        if not isinstance(weight, (int, float)) or weight != weight:
            raise ValueError("weight must be a real number")
        existing = self._find(word)
        is_new = existing is None or not existing.end
        node = self.root
        if is_new:
            node.count += 1
        for ch in word:
            node = node.kids.setdefault(ch, _Node())
            if is_new:
                node.count += 1
        node.end, node.weight, node.payload = True, weight, payload
        return is_new

    def get(self, word, default=None):
        """Exact lookup -> (weight, payload) or default."""
        node = self._find(word)
        if node is None or not node.end:
            return default
        return (node.weight, node.payload)

    def delete(self, word):
        """Remove word; prune empty branches. Returns True if it was present."""
        _check(word)
        path = [self.root]
        for ch in word:
            nxt = path[-1].kids.get(ch)
            if nxt is None:
                return False
            path.append(nxt)
        if not path[-1].end:
            return False
        last = path[-1]
        last.end, last.weight, last.payload = False, 0, None
        for node in path:
            node.count -= 1
        for i in range(len(word), 0, -1):
            if path[i].count == 0:
                del path[i - 1].kids[word[i - 1]]
            else:
                break
        return True

    def count_prefix(self, prefix):
        node = self._find(prefix)
        return 0 if node is None else node.count

    def _iter(self, node, prefix):
        stack = [(node, prefix)]
        while stack:
            n, p = stack.pop()
            if n.end:
                yield p, n
            for ch, kid in n.kids.items():
                stack.append((kid, p + ch))

    def complete(self, prefix, limit=10):
        """Words starting with prefix, ranked by weight desc then alphabetically; at most `limit`."""
        if limit is not None and limit < 0:
            raise ValueError("limit must be >= 0")
        node = self._find(prefix)
        if node is None:
            return []
        items = ((-n.weight, w, n.payload) for w, n in self._iter(node, prefix))
        key = lambda t: (t[0], t[1])
        best = sorted(items, key=key) if limit is None else heapq.nsmallest(limit, items, key=key)
        return [(w, -nw, pl) for nw, w, pl in best]

    def words(self):
        return sorted(w for w, _ in self._iter(self.root, ""))

    def longest_common_prefix(self):
        """LCP of all stored words ('' if empty)."""
        node, out = self.root, []
        if node.count == 0:
            return ""
        while not node.end and len(node.kids) == 1:
            ch, node = next(iter(node.kids.items()))
            out.append(ch)
        return "".join(out)


def longest_common_prefix(strings):
    strings = list(strings)
    if not strings:
        return ""
    lo, hi = min(strings), max(strings)  # LCP of the set == LCP of its lexicographic extremes
    i = 0
    while i < len(lo) and lo[i] == hi[i]:
        i += 1
    return lo[:i]


def _selftest():
    rng = random.Random(11)
    results = []

    def check(desc, ok):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + desc)

    alpha = "ABCDE"
    words = {}
    for _ in range(2000):
        w = "".join(rng.choice(alpha) for _ in range(rng.randrange(1, 6)))
        words[w] = rng.randrange(0, 5)  # many weight ties to exercise alphabetical tie-break
    t = Trie()
    for w, wt in words.items():
        t.insert(w, weight=wt, payload=w.lower())

    def brute(prefix, limit):
        m = sorted(((w, wt) for w, wt in words.items() if w.startswith(prefix)), key=lambda x: (-x[1], x[0]))
        return m if limit is None else m[:limit]

    ok = True
    n_q = 0
    for _ in range(300):
        p = "".join(rng.choice(alpha) for _ in range(rng.randrange(0, 4)))
        lim = rng.choice([None, 0, 1, 3, 10, 50])
        got = [(w, wt) for w, wt, _ in t.complete(p, lim)]
        ok &= got == brute(p, lim)
        n_q += 1
    check("completions equal brute-force filter+sort on %d random queries over %d words" % (n_q, len(words)), ok)

    ok = all(t.count_prefix(p) == sum(1 for w in words if w.startswith(p))
             for p in ["", "A", "AB", "EDC", "ZZ"] + ["".join(rng.choice(alpha) for _ in range(2)) for _ in range(50)])
    check("count_prefix equals brute-force count for 55 prefixes (len=%d)" % len(t), ok and len(t) == len(words))

    ok = all(t.get(w) == (wt, w.lower()) for w, wt in words.items()) and t.get("ZZZ") is None \
        and t.get("ABCDEF") is None
    check("exact lookup returns (weight, payload) for all words, None for absent", ok)

    dels = rng.sample(sorted(words), 700)
    ok = True
    for w in dels:
        ok &= t.delete(w)
        del words[w]
    ok &= not t.delete(dels[0])  # second delete is a no-op
    ok &= t.words() == sorted(words) and len(t) == len(words)
    ok &= all(brute(p, 5) == [(w, wt) for w, wt, _ in t.complete(p, 5)] for p in ["", "A", "BC", "E", "DA"])
    check("after deleting 700 words: word set, size and completions still match brute force", ok)

    t2 = Trie(["prefix"])
    t2.delete("prefix")
    check("delete prunes dead branches (root has no children left)", t2.root.kids == {} and len(t2) == 0)

    t3 = Trie()
    t3.insert("AAPL", 1)
    t3.insert("AAPL", 9, "apple")
    check("re-insert updates weight/payload without double counting",
          len(t3) == 1 and t3.get("AAPL") == (9, "apple") and t3.count_prefix("AA") == 1)

    ok = True
    for _ in range(200):
        s = ["".join(rng.choice("ab") for _ in range(rng.randrange(0, 5))) for _ in range(rng.randrange(1, 6))]
        ref = ""
        for i in range(min(len(x) for x in s)):
            if all(x[i] == s[0][i] for x in s):
                ref += s[0][i]
            else:
                break
        ok &= longest_common_prefix(s) == ref and Trie(s).longest_common_prefix() == ref
    check("longest_common_prefix (function and trie) equals char-by-char reference on 200 random sets", ok)

    caught = 0
    for fn in (lambda: t.insert(123), lambda: t.complete(None), lambda: t.insert("X", weight=float("nan")),
               lambda: t.complete("A", -1)):
        try:
            fn()
        except (TypeError, ValueError):
            caught += 1
    check("bad inputs rejected (non-str key, None prefix, NaN weight, negative limit)", caught == 4)

    print("%d/%d checks passed" % (sum(results), len(results)))
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
