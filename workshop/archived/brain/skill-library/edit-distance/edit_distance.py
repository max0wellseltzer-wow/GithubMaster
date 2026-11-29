"""edit_distance - how many edits turn one string into another, the edit script, and fuzzy best-match (backs edit-distance).

Levenshtein distance counts the minimum insertions, deletions and substitutions to turn a into b; the optimal
string alignment (OSA / restricted Damerau) variant also counts an adjacent transposition ("teh" -> "the") as
one edit. This returns the distance, the actual edit script (which you can apply to get b back - so it is
checkable), a 0..1 similarity, and best_match() to find the closest choice to a query (fuzzy symbol / name
lookup, dedup, typo correction). Pure stdlib.

    from edit_distance import distance, script, similarity, best_match
    distance("kitten", "sitting")            # 3
    best_match("APPL", ["AAPL", "MSFT"])     # ("AAPL", ...)
    python edit_distance.py --selftest
"""
from __future__ import annotations

import sys


def distance(a: str, b: str, transpositions: bool = False) -> int:
    """Levenshtein distance; with transpositions=True, OSA distance (adjacent swap costs 1)."""
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if transpositions and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[n][m]


def script(a: str, b: str) -> list:
    """An optimal Levenshtein edit script as ("keep"|"sub"|"ins"|"del", char) ops, in order."""
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            ops.append(("keep" if a[i - 1] == b[j - 1] else "sub", b[j - 1]))
            i, j = i - 1, j - 1
        elif j > 0 and d[i][j] == d[i][j - 1] + 1:
            ops.append(("ins", b[j - 1]))
            j -= 1
        else:
            ops.append(("del", a[i - 1]))
            i -= 1
    return ops[::-1]


def apply_script(ops) -> str:
    """Rebuild the target from a script (keep/sub/ins produce a char; del produces none)."""
    return "".join(c for op, c in ops if op != "del")


def similarity(a: str, b: str) -> float:
    longest = max(len(a), len(b))
    return 1.0 if longest == 0 else 1 - distance(a, b) / longest


def best_match(query: str, choices, transpositions: bool = True):
    """The choice closest to `query` (lowest distance; ties broken by order). Returns (choice, distance)."""
    best = None
    for c in choices:
        dd = distance(query.lower(), str(c).lower(), transpositions)
        if best is None or dd < best[1]:
            best = (c, dd)
    return best


def _selftest() -> bool:
    ok = {}
    ok["kitten -> sitting is 3"] = (distance("kitten", "sitting") == 3)
    ok["identical strings are 0 apart; empty vs 'abc' is 3"] = (distance("abc", "abc") == 0 and distance("", "abc") == 3)
    ok["a transposition costs 2 plain, 1 with OSA"] = (distance("teh", "the") == 2 and distance("teh", "the", True) == 1)
    ops = script("kitten", "sitting")
    ok["the edit script rebuilds the target exactly"] = (apply_script(ops) == "sitting")
    ok["the script's edit count equals the distance"] = (sum(op != "keep" for op, _ in ops) == 3)
    ok["best_match fixes a ticker typo (APPL -> AAPL)"] = (best_match("APPL", ["MSFT", "AAPL", "AMZN"])[0] == "AAPL")
    ok["similarity is 1 for equal, < 1 otherwise"] = (similarity("abc", "abc") == 1.0 and similarity("abc", "abd") < 1)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
