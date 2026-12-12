import json, sys, statistics as st
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
by = {}
for r in rows: by.setdefault((r["arm"], r.get("model")), []).append(r)
base = {}
for (a, m), rs in by.items():
    if a == "ghm": base[m] = st.median([r["ctx"] for r in rs if "ctx" in r])
out = []
for (a, m), rs in by.items():
    ok = [r for r in rs if "ctx" in r]
    if not ok: out.append((9e9, a, m, "ERR", rs[0].get("error"))); continue
    ctx = st.median(r["ctx"] for r in ok); o = st.median(r["out"] for r in ok)
    c = st.median(r["cost"] for r in ok); t = st.median(r["turns"] for r in ok)
    p = sum(r["pass_"] for r in ok)
    vs = f"{(ctx / base[m] - 1) * 100:+.0f}%" if m in base else "-"
    out.append((ctx, a, m, f"{p}/{len(rs)}", f"ctx {ctx:>8,.0f}  vs-ghm {vs:>5}  out {o:>5,.0f}  turns {t:>4}  ${c:.4f}"))
for x in sorted(out): print(f"{x[1]:<28}{x[2]:<7}{x[3]:<5} {x[4]}")
