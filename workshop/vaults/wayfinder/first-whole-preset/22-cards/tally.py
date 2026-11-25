"""Median list $ per arm against base, right answers, turns; and the same median reweighed three ways (the meter is
the single point of failure): list (claude's own total), read at 0.05 instead of 0.1, and 5-minute writes (1.25) for 1-hour.
    python tally.py <rows.tsv> [--skip-first]"""
import csv, statistics as st, sys, collections
rows = collections.defaultdict(list)
for r in csv.reader(open(sys.argv[1]), delimiter="\t"):
    if len(r) < 10 or r[2] == "ERR": rows[r[0]].append(None); continue
    i, right, turns, inp, cw, cr, out, usd = int(r[1]), int(r[2]), int(r[3]), int(r[4]), int(r[5]), int(r[6]), int(r[7]), float(r[8])
    if "--skip-first" in sys.argv and i == 1: continue
    rows[r[0]].append(dict(right=right, turns=turns, usd=usd, inp=inp + 0.05 * cr + 2 * cw + 5 * out, w5=inp + 0.1 * cr + 1.25 * cw + 5 * out,
                           l=inp + 0.1 * cr + 2 * cw + 5 * out))
med = lambda k, key: st.median(x[key] for x in rows[k] if x)
b = {key: med("base", key) for key in ("usd", "inp", "w5")}
for k in sorted(rows, key=lambda k: med(k, "usd")):
    ok = [x for x in rows[k] if x]
    print(f"{k:58s} ${med(k,'usd'):.5f} {100*(med(k,'usd')/b['usd']-1):+4.0f}% | read.05 {100*(med(k,'inp')/b['inp']-1):+4.0f}% | 5m {100*(med(k,'w5')/b['w5']-1):+4.0f}% | right {sum(x['right'] for x in ok)}/{7*len(ok)} | turns {[x['turns'] for x in ok]} | err {len(rows[k])-len(ok)}")
