#!/usr/bin/env python3
"""Left: how many faults are still unseen, from hunts that did not see each other's finds.

    python3 left.py count HUNTS.json      {"hunts": [{"name": "...", "look": "...", "told": false, "found": ["id", ...]}, ...]}
                                          ids name the same fault the same way across hunts (match them first, with a judge)
    python3 left.py --selftest

Only hunts that were not told earlier finds count, and only one hunt per way of looking ("look"): hunters who look the
same way find the same easy faults, so the count comes out far too low. Measured on one package with 46 faults found in all:
two plain hunts counted 37; any two hunts with different looks counted 17 to 35; four different looks counted 45 to 46 on
average; five counted 53. So with fewer than 4 different looks it gives only a floor (CANNOT TELL how many are left).
It gives two lower bounds, Chao2 and the second-order jackknife, and uses the larger. Standard library only.
Exit 0 a count, 2 CANNOT TELL (too few different looks, or input it cannot read)."""
import json, math, sys
from collections import Counter

def bounds(sets):
    """sets: one set of fault ids per hunt -> (seen, chao2, jackknife2, f1, f2)"""
    m = len(sets); seen = Counter(i for s in sets for i in set(s)); S = len(seen); c = Counter(seen.values()); f1, f2 = c[1], c[2]
    chao = S + (m - 1) / m * f1 * (f1 - 1) / (2 * (f2 + 1)) if m > 1 else S
    jack = S + f1 * (2 * m - 3) / m - f2 * (m - 2) ** 2 / (m * (m - 1)) if m > 1 else S
    return S, chao, max(jack, S), f1, f2

def count(H):
    if not isinstance(H, dict) or not isinstance(H.get("hunts"), list):
        raise ValueError('the file must be {"hunts": [{"name", "look", "told", "found": [...]}, ...]}')
    use, skipped, looks = [], [], set()
    for h in H["hunts"]:
        if h.get("told"):
            skipped.append(f"{h.get('name')} (was told earlier finds)"); continue
        look = str(h.get("look") or h.get("name")).strip().lower()
        if look in looks:
            skipped.append(f"{h.get('name')} (looked the same way as another)"); continue
        looks.add(look); use.append(set(map(str, h.get("found") or [])))
    S, chao, jack, f1, f2 = bounds(use)
    est = max(chao, jack)
    head = f"{len(use)} hunt(s) with different looks saw {S}; seen once {f1}, twice {f2}"
    if skipped: head += "; left out: " + ", ".join(skipped)
    if len(use) < 4:
        return 2, head + f"\nCANNOT TELL how many are left: at least {math.ceil(est)} (Chao2 {chao:.0f}, jackknife {jack:.0f}), and with fewer than 4 different looks that floor has run far too low. Run more hunts that look in other ways, not told the finds."
    left = est - S
    return 0, head + f"\nAt least {math.ceil(est)} in all (Chao2 {chao:.0f}, jackknife {jack:.0f}), so at least {math.ceil(left)} not seen yet: {S / est:.0%} seen. Both are lower bounds."

def main(a):
    if a[:1] == ["--selftest"]: return selftest()
    if a[:1] == ["count"] and len(a) == 2:
        try: c, t = count(json.load(open(a[1], encoding="utf-8")))
        except (OSError, ValueError) as e: print(f"CANNOT TELL: bad input ({e})"); return 2
        print(t); return c
    print(__doc__); return 2

def selftest():
    import random
    q = []
    # the measured package: faults seen by each of the 5 different looks, rebuilt as a fixed example
    r = random.Random(4); faults = range(60)
    def hunt(look_bias, p):  # each look sees its own kind of fault well and the rest poorly
        return {i for i in faults if r.random() < (p if i % 5 == look_bias else p / 5)}
    alike = [hunt(0, .8), hunt(0, .8)]; diff = [hunt(k, .8) for k in range(5)]
    sa, ca, ja, *_ = bounds(alike); sd, cd, jd, *_ = bounds(diff)
    q.append((f"two alike hunts count far too low ({max(ca, ja):.0f} of 60)", max(ca, ja) < 45))
    q.append((f"five different looks come closer to 60 ({max(cd, jd):.0f}) than two alike ({max(ca, ja):.0f})", abs(max(cd, jd) - 60) < abs(max(ca, ja) - 60)))
    H = {"hunts": [{"name": f"h{k}", "look": "plain", "found": sorted(map(str, s))} for k, s in enumerate(alike)]}
    q.append(("the same look twice counts once", "looked the same way" in count(H)[1] and count(H)[0] == 2))
    H = {"hunts": [{"name": f"h{k}", "look": f"l{k}", "found": sorted(map(str, s))} for k, s in enumerate(diff)] + [{"name": "t", "look": "x", "told": True, "found": ["999"]}]}
    c, t = count(H); q.append(("told hunts are left out, five looks give a count", c == 0 and "was told" in t and "999" not in t))
    q.append(("three looks give only a floor", count({"hunts": H["hunts"][:3]})[0] == 2))
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()): bad = main(["count", "/nonexistent.json"])
    q.append(("bad input is CANNOT TELL", bad == 2))
    S, ch, jk, f1, f2 = bounds([{"a", "b", "c"}, {"a", "d"}, {"e"}, {"a", "b"}]); q.append(("known small case", (S, f1, f2) == (5, 3, 1) and abs(ch - 6.125) < 1e-9))
    for n, o in q: print("ok  " if o else "FAIL", n)
    return 0 if all(o for _, o in q) else 1

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
