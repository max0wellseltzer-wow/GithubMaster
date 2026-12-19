"""Quick data QC on a CSV. Usage: python3 -I qc.py FILE.csv [--key COL] [--qty COL --price COL --total COL]
Prints rows, per-column type/missing/range, duplicate keys, ID gaps, ragged rows, top outliers
(by median/MAD), qty*price vs total mismatches, and Benford leading-digit chi-square. Stdlib only."""
import csv
import math
import statistics
import sys
from collections import Counter

BENFORD = [math.log10(1 + 1 / d) for d in range(1, 10)]


def num(s):
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def benford(vals):
    ds = [int(f"{abs(v):.15e}"[0]) for v in vals if v and abs(v) > 0]
    n = len(ds)
    if n < 30:
        return f"Benford: n={n}, too few (<30) to read; chi-square not reported"
    c = Counter(ds)
    chi = sum((c.get(d, 0) - n * BENFORD[d - 1]) ** 2 / (n * BENFORD[d - 1]) for d in range(1, 10))
    return f"Benford: n={n}, chi2={chi:.1f} (8 df; > 15.5 is p<0.05), share of 1s={c.get(1,0)/n:.0%} (expected 30%), 9s={c.get(9,0)/n:.0%} (expected 5%)"


def main(a):
    if len(a) < 2:
        print(__doc__)
        return 2
    opt = {a[i]: a[i + 1] for i in range(2, len(a) - 1, 2) if a[i].startswith("--")}
    rows = list(csv.reader(open(a[1], encoding="utf-8", errors="replace", newline="")))
    head, body = rows[0], rows[1:]
    print(f"rows={len(body)} cols={len(head)}")
    ragged = [i + 2 for i, r in enumerate(body) if len(r) != len(head)]
    if ragged:
        print(f"RAGGED: {len(ragged)} rows with wrong field count, first at line {ragged[0]}")
    cols = {h: [r[i] if i < len(r) else "" for r in body] for i, h in enumerate(head)}
    for h, v in cols.items():
        ne = [x for x in v if x.strip()]
        nums = [num(x) for x in ne]
        isnum = ne and all(x is not None for x in nums)
        line = f"- {h}: {'number' if isnum else 'text'}, missing={len(v)-len(ne)}"
        if isnum:
            line += f", min={min(nums):g}, median={statistics.median(nums):g}, max={max(nums):g}"
            med = statistics.median(nums)
            mad = statistics.median([abs(x - med) for x in nums]) or 1e-9
            out = sorted(nums, key=lambda x: -abs(x - med))[:3]
            far = [x for x in out if abs(x - med) / mad > 10]
            if far:
                line += f", OUTLIERS(>10 MAD): {far}"
        print(line)
    k = opt.get("--key")
    if k in cols:
        d = [x for x, c in Counter(cols[k]).items() if c > 1]
        print(f"duplicate keys in {k}: {len(d)}" + (f", first {d[0]!r}" if d else ""))
        ids = sorted(int(x) for x in cols[k] if x.isdigit())
        gaps = [i for i in range(ids[0], ids[-1] + 1) if i not in set(ids)] if ids else []
        print(f"ID gaps in {k}: {len(gaps)}" + (f", first {gaps[0]}" if gaps else ""))
    q, p, t = opt.get("--qty"), opt.get("--price"), opt.get("--total")
    if q in cols and p in cols and t in cols:
        bad = [i + 2 for i in range(len(body)) if None not in (num(cols[q][i]), num(cols[p][i]), num(cols[t][i]))
               and abs(num(cols[q][i]) * num(cols[p][i]) - num(cols[t][i])) > 0.01 * max(1, abs(num(cols[t][i])))]
        print(f"qty*price != total: {len(bad)} rows" + (f", first at line {bad[0]}" if bad else ""))
    for h, v in cols.items():
        ns = [num(x) for x in v if x.strip()]
        if ns and None not in ns and len(ns) >= 30:
            print(f"{h}: " + benford(ns))
    return 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    try:
        sys.exit(main(sys.argv))
    except OSError as e:
        sys.exit(f"qc: {e.strerror}: {e.filename}\nusage: python3 -I qc.py FILE.csv [--key COL] [--qty COL --price COL --total COL]")
