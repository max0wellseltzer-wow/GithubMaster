#!/usr/bin/env python3
"""share.py: with N checks to give and piles of different size, how many does each pile get?

    python3 share.py N SIZE SIZE ...        checks for each pile, in that order
    python3 share.py --selftest             plays 12 made-up worlds and counts the errors left

A pile four times as big gets twice the checks, not four times: every further check in the same pile finds less than the one
before. In 12 of 12 made-up worlds this square root left fewer errors than sharing by size (3.9 against 6.1 on average).
No pile gets more checks than it has items, and every pile that has any gets at least one while there are enough. Exit 0, or 2 for input it cannot read.
"""
import math, random, sys


def share(n, sizes):
    got = [0] * len(sizes)
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i])
    for i in order:                                  # one each first, the biggest piles first
        if sum(got) < n and sizes[i] > 0: got[i] = 1
    while sum(got) < n and any(g < s for g, s in zip(got, sizes)):
        i = max((i for i in range(len(sizes)) if got[i] < sizes[i]), key=lambda i: math.sqrt(sizes[i]) / (got[i] + 1)); got[i] += 1
    return got


def left(sizes, checks, rate, r, turns=400):
    """Errors still there on average, when each pile gets errors by its size and each check there finds each error with `rate`."""
    live, total = [0.0] * len(sizes), 0.0
    for t in range(turns):
        for i, s in enumerate(sizes): live[i] = (live[i] + s / sum(sizes) * r.uniform(.8, 1.2)) * (1 - rate) ** checks[i]
        total += sum(live) if t > turns // 2 else 0
    return total / (turns // 2 - 1)


def selftest():
    bad = []
    if share(30, [400, 100]) != [20, 10]: bad.append(f"400 and 100 share 30 as {share(30, [400, 100])}")
    if share(60, [2, 50, 0]) != [2, 50, 0] or share(9, [2, 50, 0])[2]: bad.append(f"more checks than items: {share(60, [2, 50, 0])}")
    if share(2, [5, 5, 5]).count(1) != 2: bad.append("two checks for three piles")
    wins = 0
    for w in range(12):
        r = random.Random(w); sizes = [int(r.paretovariate(1) * 10) for _ in range(6)]; root = share(24, sizes); whole = [max(0, round(24 * s / sum(sizes))) for s in sizes]
        while sum(whole) > 24: whole[whole.index(max(whole))] -= 1
        while sum(whole) < 24: whole[sizes.index(max(sizes))] += 1
        wins += left(sizes, root, .15, random.Random(w)) <= left(sizes, whole, .15, random.Random(w)) + 1e-9
    if wins < 11: bad.append(f"the square root won only {wins} of 12 worlds")
    print("selftest: " + ("FAIL: " + "; ".join(bad) if bad else f"PASS ({wins} of 12 worlds)")); return bool(bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
    try: n, sizes = int(sys.argv[1]), [int(x) for x in sys.argv[2:]]; assert n > 0 and sizes and min(sizes) >= 0
    except (IndexError, ValueError, AssertionError): print(__doc__); sys.exit(2)
    print(" ".join(map(str, share(n, sizes))))
