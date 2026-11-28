"""Confusion table from results.jsonl. Usage: confusion.py FILE [ARM] | confusion.py selftest"""
import collections as C, json, sys
def table(rows, arm=None):
    return C.Counter((r["key"], r["got"]) for r in rows if not arm or r["arm"] == arm)
a = sys.argv[1:]
if a == ["selftest"]:
    t = table([dict(arm="x", key="A", got="B"), dict(arm="y", key="A", got="A")], "x")
    assert t == {("A", "B"): 1}
    print("selftest passed")
else:
    rows = [json.loads(l) for l in open(a[0], encoding="utf8") if l.strip()]
    t = table(rows, a[1] if len(a) > 1 else None)
    right = sum(v for k, v in t.items() if k[0] == k[1])
    print(f"{sum(t.values())} answers, {right} right")
    for (k, g), v in sorted(t.items(), key=lambda x: -x[1]):
        if k != g:
            print(f"{v:4d}  should be {k}, said {g}")
