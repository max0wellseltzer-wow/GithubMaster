import json, glob, statistics as st, collections
c = collections.defaultdict(list)
for f in sorted(glob.glob("runs/*.json")):
    r = json.load(open(f)); t = r["turns"]
    usd = max((x.get("usd") or 0 for x in t), default=0); g = r["grade"].splitlines()[-1] if r["grade"] else "?"
    ok = len([x for x in t if "usd" in x]) == 8
    c[r["arm"]].append((usd, g, r["secs"], ok, sum(x.get("read") or 0 for x in t), sum(x.get("write") or 0 for x in t)))
base = st.median([x[0] for x in c["stock"]]) if c["stock"] else None
for a, xs in c.items():
    m = st.median([x[0] for x in xs])
    print(f"{a:12} n={len(xs)} median ${m:.4f} ({((m/base-1)*100 if base else 0):+.0f}% v stock)  " + "  ".join(
        f"[${x[0]:.4f} {x[1].replace('PASSED ','')} {x[2]}s read {x[4]//1000}k write {x[5]//1000}k{'' if x[3] else ' INCOMPLETE'}]" for x in xs))
