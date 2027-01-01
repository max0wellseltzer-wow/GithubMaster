#!/usr/bin/env python3
"""totals.py: a true rate from many machine guesses and a few careful hand checks, with a range that means it.

    python3 totals.py pick FILE.csv N     name N rows to check by hand, drawn by lot (same file, same draw)
    python3 totals.py total FILE.csv      the rate, its 95% range, and what the hand checks alone would say
    python3 totals.py --selftest          the promise, tested on 24 made-up worlds where the truth is known
                                                 (aim 95 in 100; it fails under 93, or if a good machine does not narrow the range)

FILE.csv needs the columns "machine" (1 or 0, the cheap guess, on every row) and "hand" (1 or 0, or empty when nobody
checked). Fill in "hand" for the picked rows and run total again: the file itself is the state, so any session can go on.

How: the rows split into those the machine calls yes and those it calls no. The hand checks tell how often it is right in
each part, and the parts are put together by their true sizes. A machine that is any good makes both parts nearly pure,
so the range shrinks. A useless machine costs little and does not help. The range joins two Wilson ranges (Zou and
Donner's way), so it stays honest when the few checks all agree, where the usual formula says "plus or minus nothing".
With fewer than 40 hand checks it warns: tested with 20, the range held the truth only 92 times in 100 when the rate was
rare and the machine useless. It also does not help when under 3 in 100 rows are truly yes: there, plain checks do better.
Only draws made by lot count: a hand check chosen because it looked odd ruins the promise, and no code can see that.
"""
import csv, math, random, sys

Z = 1.959964


def wilson(k, n):
    if n == 0: return 0.0, 0.5, 1.0
    p = k / n; d = 1 + Z * Z / n; mid = (p + Z * Z / (2 * n)) / d; h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0, mid - h), p, min(1, mid + h)


def total(rows):
    """rows: (machine, hand or None). The share of true yes among all rows."""
    N = len(rows); est, low, high, parts = 0.0, 0.0, 0.0, []
    for m in (1, 0):
        part = [h for g, h in rows if g == m]; seen = [h for h in part if h is not None]
        if not part: continue
        w = len(part) / N; lo, p, hi = wilson(sum(seen), len(seen))
        est += w * p; low += (w * (p - lo)) ** 2; high += (w * (hi - p)) ** 2; parts.append((m, len(part), len(seen), sum(seen)))
    seen = [h for _, h in rows if h is not None]; alone = wilson(sum(seen), len(seen))
    return {"rate": est, "low": max(0, est - math.sqrt(low)), "high": min(1, est + math.sqrt(high)), "alone": alone, "parts": parts, "N": N}


def pick(machine, n, seed=0):
    """Row numbers to check, by lot: shared by the size of the parts, but at least 5 (or 1 in 8) from each. Half and half, as
    it was, made the range up to 1.4 times wider than plain checks when the machine rarely says yes."""
    rng = random.Random(f"{seed}{len(machine)}"); parts = {m: [i for i, g in enumerate(machine) if g == m] for m in (1, 0)}
    few = min(n // 2, max(5, n // 8)); a = round(n * len(parts[1]) / max(1, len(machine))); a = min(max(a, few), n - few); a = min(len(parts[1]), max(n - len(parts[0]), a)); return sorted(rng.sample(parts[1], a) + rng.sample(parts[0], min(len(parts[0]), n - a)))


def world(rng, N, rate, right_yes, right_no):
    truth = [rng.random() < rate for _ in range(N)]
    return truth, [int(rng.random() < right_yes) if t else int(rng.random() > right_no) for t in truth]


def selftest(tries=1500):
    rng = random.Random(7); bad = []; print("true rate, machine right on yes/no, hand checks -> range held the truth, its width, width of hand checks alone (plain draw)")
    for rate in (.03, .2, .5, .9):
        for ry, rn in ((.95, .97), (.8, .8), (.5, .5)):
            for n in (40, 100):
                hold = wide = alone = held2 = 0
                for _ in range(tries):
                    truth, g = world(rng, 600, rate, ry, rn); chosen = set(pick(g, n, rng.random())); t = sum(truth) / 600
                    r = total([(g[i], int(truth[i]) if i in chosen else None) for i in range(600)])
                    hold += r["low"] <= t <= r["high"]; wide += r["high"] - r["low"]
                    a = wilson(sum(truth[i] for i in rng.sample(range(600), n)), n); alone += a[2] - a[0]; held2 += a[0] <= t <= a[2]
                c = hold / tries; print(f"  {rate:4} {ry}/{rn} {n:3}  {100 * c:5.1f}%  {wide / tries:.3f}  {alone / tries:.3f}")
                bad += [f"held only {c:.3f} at {rate} {ry} {n}"] * (c < .93)
                bad += [f"a good machine must narrow the range at {rate} {n}"] * (ry == .95 and rate >= .2 and wide >= alone)
    all_agree = total([(1, 1)] * 10 + [(0, 0)] * 10 + [(1, None)] * 200 + [(0, None)] * 200)
    bad += ["twenty agreeing checks may not give a range of nothing"] * (all_agree["high"] - all_agree["low"] < .05)
    print("selftest: " + ("FAIL: " + "; ".join(bad) if bad else "PASS")); return bool(bad)


def main(a):
    if a == ["--selftest"]: return selftest()
    if len(a) < 2 or a[0] not in ("pick", "total"): print(__doc__); return 2
    rows = list(csv.DictReader(open(a[1], newline="", encoding="utf-8-sig")))
    word = {"1": 1, "0": 0, "yes": 1, "no": 0, "true": 1, "false": 0, "1.0": 1, "0.0": 0}
    for i, x in enumerate(rows):
        m, h = (x.get("machine") or "").strip().lower(), (x.get("hand") or "").strip().lower()
        if m not in word or h and h not in word: print(f"NO ANSWER: line {i + 2} has machine {m!r} and hand {h!r}; only 1 and 0 (or yes and no) are read"); return 2
        x["machine"] = word[m]; x["hand"] = str(word[h]) if h else ""
    if not rows or a[0] == "pick" and len(a) < 3: print("NO ANSWER: no rows, or no number of rows to pick"); return 2
    if a[0] == "pick":
        for i in pick([int(r["machine"]) for r in rows], int(a[2])): print(i + 2, *[v for k, v in rows[i].items() if k not in ("machine", "hand")][:3], sep="\t")   # line in the file
        return 0
    r = total([(int(x["machine"]), int(x["hand"]) if (x.get("hand") or "").strip() else None) for x in rows])
    print(f"{100 * r['rate']:.1f}% ({100 * r['low']:.1f}% to {100 * r['high']:.1f}%), about {r['rate'] * r['N']:.0f} of {r['N']}")
    lo, p, hi = r["alone"]; print(f"  the hand checks alone would say {100 * p:.1f}% ({100 * lo:.1f}% to {100 * hi:.1f}%)")
    for m, size, seen, yes in r["parts"]: print(f"  machine says {'yes' if m else 'no'}: {size} rows, {seen} checked by hand, {yes} truly yes")
    if sum(p[2] for p in r["parts"]) < 40: print("  Fewer than 40 hand checks: the range can be a little too sure of itself.")
    if any(seen == 0 for _, _, seen, _ in r["parts"]): print("  One part has no hand check at all, so its share is a blank: check some rows there.")
    return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
