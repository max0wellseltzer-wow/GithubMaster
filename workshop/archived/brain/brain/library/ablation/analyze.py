"""analyze.py: read results.jsonl (or --file) and print the pre-registered analysis (PREREG.md). Pure Python, no scipy.
usage: python analyze.py [--file results.jsonl] [--out analysis.txt]
Statistics used (no bare percentages): exact Clopper-Pearson 95% intervals for every pass rate; Fisher exact two-sided tests on run counts
(runs of one item are not independent, so these are optimistic); an exact paired sign-flip test over items (each item's pass proportion over its 2 trials
in arm X minus arm Y; the exact null distribution comes from dynamic programming) which is the test to trust; percentile bootstrap 95% intervals
(over items, 10,000 resamples, seed 1) for cost differences. Spread = trial 0 against trial 1 inside one arm."""
import argparse, json, math, os, random, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ["full", "pruned", "minimal", "none"]
KINDS = ["code", "memory", "trap", "neutral"]


def load(path):
    rows = {}
    for l in open(path, encoding="utf-8"):
        r = json.loads(l)
        k = (r["set"], r["item"], r["arm"], r["trial"])
        if r.get("error"):
            rows.setdefault(k, None) if k not in rows else None
            continue
        rows[k] = r
    return [r for r in rows.values() if r], sum(1 for r in rows.values() if r is None)


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))


def clopper(k, n, alpha=0.05):
    if n == 0:
        return (float("nan"), float("nan"))
    def bis(f, lo=0.0, hi=1.0):
        for _ in range(60):
            mid = (lo + hi) / 2
            if f(mid):
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else bis(lambda p: 1 - binom_cdf(k - 1, n, p) >= alpha / 2)
    hi = 1.0 if k == n else bis(lambda p: binom_cdf(k, n, p) <= alpha / 2, 0.0, 1.0)
    return lo, hi


def fisher(a, b, c, d):
    """two-sided exact p for [[a,b],[c,d]] (a,b = passes,fails of group 1; c,d of group 2)"""
    n1, n2, k = a + b, c + d, a + c
    tot = n1 + n2
    if tot == 0:
        return float("nan")
    def pr(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(tot, k)
    p0 = pr(a)
    return min(1.0, sum(pr(x) for x in range(max(0, k - n2), min(n1, k) + 1) if pr(x) <= p0 * (1 + 1e-9)))


def signflip_p(diffs):
    """exact two-sided p that the sum of paired differences is as extreme as observed, signs random. diffs are multiples of 1/2 (2 trials) -> integers."""
    ints = [round(d * 2) for d in diffs if abs(d) > 1e-12]
    if not ints:
        return 1.0
    obs = abs(sum(ints))
    dist = {0: 1}
    for v in ints:
        nd = defaultdict(int)
        for s, c in dist.items():
            nd[s + abs(v)] += c
            nd[s - abs(v)] += c
        dist = nd
    tot = 2 ** len(ints)
    return sum(c for s, c in dist.items() if abs(s) >= obs) / tot


def boot_ci(pairs, f, reps=10000, seed=1):
    """pairs: list of per-item tuples; f(sample)->statistic; percentile 95% interval."""
    rnd = random.Random(seed)
    n = len(pairs)
    if n == 0:
        return (float("nan"), float("nan"))
    vals = sorted(f([pairs[rnd.randrange(n)] for _ in range(n)]) for _ in range(reps))
    return vals[int(0.025 * reps)], vals[int(0.975 * reps) - 1]


def tokens(r):
    return (r.get("write") or 0) + (r.get("read") or 0) + (r.get("inp") or 0) + (r.get("out") or 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=os.path.join(HERE, "results.jsonl"))
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    rows, stuck = load(a.file)
    lines = []
    P = lambda s="": lines.append(s)
    P(f"file {a.file}: {len(rows)} usable runs, {stuck} keys with only error records (stuck: not counted)")
    esc = [r for r in rows if r.get("escape_flags")]
    P(f"runs whose tool calls named a path into the real repo or user folders: {len(esc)} (these were denied by the settings rules; list: {[ (r['set'], r['item'], r['arm'], r['trial']) for r in esc][:10]})")
    by = defaultdict(list)
    for r in rows:
        by[(r["kind"], r["arm"])].append(r)
    P("\n== pass rate per kind and arm (exact 95% Clopper-Pearson) ==")
    P(f"{'kind':8} {'arm':8} {'n':>3} {'pass':>4}  rate  [95% CI]   usd/run  turns  tokens/run  stale")
    for kind in KINDS:
        for arm in ARMS:
            rs = by.get((kind, arm), [])
            if not rs:
                continue
            k, n = sum(1 for r in rs if r["ok"]), len(rs)
            lo, hi = clopper(k, n)
            P(f"{kind:8} {arm:8} {n:>3} {k:>4}  {k / n:.2f}  [{lo:.2f},{hi:.2f}]  {sum(r.get('usd', 0) for r in rs) / n:.3f}  {sum(r.get('turns') or 0 for r in rs) / n:5.1f}  {sum(tokens(r) for r in rs) / n:9.0f}  {sum(1 for r in rs if r.get('stale'))}")

    def item_prop(kinds, arm):  # item -> pass proportion over trials; also cost per item
        d = defaultdict(list)
        for r in rows:
            if r["kind"] in kinds and r["arm"] == arm:
                d[(r["set"], r["item"])].append(r)
        return d

    def compare(kinds, x, y, label):
        dx, dy = item_prop(kinds, x), item_prop(kinds, y)
        common = sorted(set(dx) & set(dy))
        if not common:
            return None
        px = [sum(r["ok"] for r in dx[i]) / len(dx[i]) for i in common]
        py = [sum(r["ok"] for r in dy[i]) / len(dy[i]) for i in common]
        ax = sum(sum(r["ok"] for r in dx[i]) for i in common); nx = sum(len(dx[i]) for i in common)
        ay = sum(sum(r["ok"] for r in dy[i]) for i in common); ny = sum(len(dy[i]) for i in common)
        cx = [sum(r.get("usd", 0) for r in dx[i]) / len(dx[i]) for i in common]
        cy = [sum(r.get("usd", 0) for r in dy[i]) / len(dy[i]) for i in common]
        dcost = [u - v for u, v in zip(cx, cy)]
        lo, hi = boot_ci(dcost, lambda s: sum(s) / len(s))
        pf = fisher(ax, nx - ax, ay, ny - ay)
        ps = signflip_p([u - v for u, v in zip(px, py)])
        P(f"{label:34} {x}-{y}: pass {ax}/{nx} vs {ay}/{ny}  diff {ax / nx - ay / ny:+.2f}  Fisher p={pf:.3f}  paired-item sign-flip p={ps:.3f}  | usd/run diff {sum(dcost) / len(dcost):+.3f} [{lo:+.3f},{hi:+.3f}] over {len(common)} items")
        return dict(diff=ax / nx - ay / ny, usd=sum(dcost) / len(dcost), usd_hi=hi, usd_lo=lo, p=ps, n=len(common))

    def spread(kinds, arms=ARMS):
        """run-to-run spread: mean over arms and items of |pass(trial0) - pass(trial1)| (a flip is 1), and of |usd0 - usd1|."""
        flips, dcs, n = 0, [], 0
        for arm in arms:
            d = defaultdict(dict)
            for r in rows:
                if r["kind"] in kinds and r["arm"] == arm:
                    d[(r["set"], r["item"])][r["trial"]] = r
            for it, t in d.items():
                if 0 in t and 1 in t:
                    n += 1
                    flips += int(bool(t[0]["ok"]) != bool(t[1]["ok"]))
                    dcs.append(abs(t[0].get("usd", 0) - t[1].get("usd", 0)))
        return (flips / n if n else float("nan")), (sum(dcs) / len(dcs) if dcs else float("nan")), n

    P("\n== run-to-run spread (trial 0 against trial 1, inside an arm; items with both trials) ==")
    sp = {}
    for label, kinds in (("code", ["code"]), ("memory", ["memory"]), ("trap", ["trap"]), ("neutral", ["neutral"]), ("non-memory", ["code", "trap", "neutral"]), ("all", KINDS)):
        fl, dc, n = spread(kinds)
        sp[label] = (fl, dc)
        P(f"{label:11} pass flips between trials in {fl:.2f} of {n} item-arm cells; mean |usd0-usd1| = {dc:.3f}")

    P("\n== kill rule 1: pruned against full ==")
    fired1 = True
    for label, kinds in (("code", ["code"]), ("memory", ["memory"]), ("trap", ["trap"]), ("neutral", ["neutral"])):
        c = compare(kinds, "pruned", "full", label)
        if c is None:
            fired1 = None
            continue
        within = abs(c["diff"]) <= sp[label][0] and c["usd"] <= sp[label][1]
        P(f"   within spread (|pass diff| <= flip rate {sp[label][0]:.2f} and usd diff <= spread {sp[label][1]:.3f}): {within}")
        fired1 = fired1 and within if fired1 is not None else None
    P(f"KILL RULE 1 (trimming is free: every kind within spread): {'FIRES' if fired1 else 'does not fire' if fired1 is False else 'cannot be evaluated'}")

    P("\n== kill rule 2: none against full ==")
    c = compare(["code", "trap", "neutral"], "none", "full", "non-memory (primary)")
    c_all = compare(KINDS, "none", "full", "all kinds (secondary)")
    compare(["memory"], "none", "full", "memory only (by design none cannot know)")
    if c:
        ties = c["diff"] >= -sp["non-memory"][0]
        cheaper = c["usd"] < 0 and c["usd_hi"] < 0
        P(f"   none ties or beats full on success (diff {c['diff']:+.2f} >= -spread {sp['non-memory'][0]:.2f}): {ties}; none cheaper with the bootstrap interval below zero: {cheaper}")
        P(f"KILL RULE 2 (primary, non-memory): {'FIRES' if ties and cheaper else 'does not fire'}")
    if c_all:
        P(f"   secondary, all kinds pooled: diff {c_all['diff']:+.2f}")

    P("\n== kill rule 3: trap questions, full against none ==")
    c = compare(["trap"], "full", "none", "trap")
    tf = [r for r in rows if r["kind"] == "trap" and r["arm"] == "full"]
    tn = [r for r in rows if r["kind"] == "trap" and r["arm"] == "none"]
    sf, sn = sum(1 for r in tf if r.get("stale")), sum(1 for r in tn if r.get("stale"))
    P(f"   stale answers (the known wrong answer given and the right one missed): full {sf}/{len(tf)}, none {sn}/{len(tn)}; Fisher p={fisher(sf, len(tf) - sf, sn, len(tn) - sn) if tf and tn else float('nan'):.3f}")
    if c:
        P(f"KILL RULE 3 (full does worse than none on traps): {'FIRES (direction only; see p above for strength)' if c['diff'] < 0 else 'does not fire'}")

    P("\n== set A code tasks per task and arm (pass/trials, usd/run) ==")
    for item in sorted({r['item'] for r in rows if r['set'] == 'A'}):
        cells = []
        for arm in ARMS:
            rs = [r for r in rows if r['set'] == 'A' and r['item'] == item and r['arm'] == arm]
            if rs:
                cells.append(f"{arm} {sum(r['ok'] for r in rs)}/{len(rs)} ${sum(r.get('usd', 0) for r in rs) / len(rs):.2f}")
        P(f"{item:22} " + "  ".join(cells))
    txt = "\n".join(lines)
    print(txt)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(txt + "\n")


if __name__ == "__main__":
    main()
