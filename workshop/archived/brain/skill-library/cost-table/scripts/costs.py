"""Cost per arm. Usage: costs.py FILE | costs.py selftest"""
import collections as C, json, sys
def table(rows):
    g = C.defaultdict(list)
    for r in rows:
        g[r["arm"]].append(r)
    out = []
    for a, v in g.items():
        right = sum(r.get("ok", r["got"] == r["key"]) for r in v)
        toks = sum(r.get("tok_out", 0) for r in v)
        out.append((a, len(v), right, round(sum(r.get("cost", 0) for r in v), 4), toks // len(v), toks // max(right, 1)))
    return sorted(out, key=lambda x: x[5])
a = sys.argv[1:]
if a == ["selftest"]:
    t = table([dict(arm="a", key="K", got="K", tok_out=100, cost=.01), dict(arm="a", key="K", got="Z", tok_out=100, cost=.01)])
    assert t == [("a", 2, 1, 0.02, 100, 200)]
    print("selftest passed")
else:
    print("arm | calls | right | $ | output tokens per case | per right answer")
    for x in table([json.loads(l) for l in open(a[0], encoding="utf8") if l.strip()]):
        print(" | ".join(str(v) for v in x))
