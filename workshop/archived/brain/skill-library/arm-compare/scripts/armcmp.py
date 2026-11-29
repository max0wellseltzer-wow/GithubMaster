"""Paired comparison of two arms. Usage: armcmp.py FILE A B [SPLIT] | armcmp.py selftest"""
import json, math, sys
def sign_p(w, l):
    n = w + l
    if not n:
        return 1.0
    k = max(w, l)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n)
def cmp(rows, a, b, split=None):
    def get(arm):
        return {r["case"]: r for r in rows if r["arm"] == arm and (not split or r["split"] == split)}
    x, y = get(a), get(b)
    ok = lambda r: r.get("ok", r["got"] == r["key"])
    both = [c for c in x if c in y]
    win = [c for c in both if ok(x[c]) and not ok(y[c])]
    loss = [c for c in both if ok(y[c]) and not ok(x[c])]
    flips = [c for c in both if x[c]["got"] != y[c]["got"]]
    return dict(n=len(both), wins=win, losses=loss, verdicts_differ=len(flips), sign_p=round(sign_p(len(win), len(loss)), 4))
a = sys.argv[1:]
if a == ["selftest"]:
    assert abs(sign_p(8, 1) - 0.0390625) < 1e-9
    assert sign_p(0, 0) == 1.0
    r = [dict(arm="a", case="1", split="d", key="K", got="K"), dict(arm="b", case="1", split="d", key="K", got="Z")]
    assert cmp(r, "a", "b")["wins"] == ["1"]
    print("selftest passed")
else:
    rows = [json.loads(l) for l in open(a[0], encoding="utf8") if l.strip()]
    print(cmp(rows, a[1], a[2], a[3] if len(a) > 3 else None))
