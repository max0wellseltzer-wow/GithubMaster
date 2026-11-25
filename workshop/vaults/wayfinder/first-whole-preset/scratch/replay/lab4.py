"""How firm is the window? The same simulation over a finer grid, with its assumptions moved, and per model."""
import pickle
import sys
from collections import defaultdict
from pathlib import Path

table = pickle.loads(Path(sys.argv[1]).read_bytes())
READ = {"claude-opus-5-5": 0.05, "claude-sonnet-5-5": 0.05, "claude-fable-5-1": 0.025, "claude-fable-5-2": 0.025}
rm = lambda r: READ.get(r["model"], 0.1)  # noqa: E731
wm = lambda r: 2.0 if r["cw1h"] else 1.25  # noqa: E731
prompt = lambda r: r["inp"] + r["cr"] + r["cw"]  # noqa: E731
inside = lambda r: r["inp"] + rm(r) * r["cr"] + 1.25 * (r["cw"] - r["cw1h"]) + 2.0 * r["cw1h"]  # noqa: E731
ok = lambda r: r["fresh"] and "inp" in r  # noqa: E731
total = sum(inside(r) + 5.0 * r["out"] for c in table for r in c["requests"] if ok(r))
mains = [c for c in table if c["where"] == "main"]
for c in mains:
    rs, marks = c["requests"], {n for n, _ in c["boundaries"]}
    for i in range(1, len(rs)):
        r, p = rs[i], rs[i - 1]
        if ok(r) and "inp" in p and r["ts"] and p["ts"]:
            gone = prompt(p) - r["cr"]
            r["idle"] = gone > max(2000, 0.05 * prompt(p)) and i not in marks and r["model"] == p["model"] and r["ts"] - p["ts"] > 3600


def simulate(cap, idle_at, after, summary, redo=0):
    """`redo`: requests done over after each compaction because the summary lost something, each at the size after it."""
    real, sim, cuts = defaultdict(float), defaultdict(float), 0
    for c in mains:
        marks, removed = {n for n, _ in c["boundaries"]}, 0
        for i, r in enumerate(c["requests"]):
            if not ok(r):
                continue
            if i in marks:
                removed = 0
            size, cost, m = prompt(r), inside(r), r["model"]
            now = size - removed
            real[m] += cost
            if now > after and ((cap and now > cap) or (idle_at and r.get("idle") and now > idle_at)):
                sim[m] += now * rm(r) + summary * 5.0 + after * wm(r) + redo * (after * rm(r) + 5.0 * r["out"])
                removed, cuts = size - after, cuts + 1
            else:
                sim[m] += cost * now / size if size else cost
    return real, sim, cuts


pct = lambda real, sim: round(100 * (sum(real.values()) - sum(sim.values())) / total, 1)  # noqa: E731
caps = (120000, 150000, 200000, 250000, 300000, 400000, 600000)
print("saving as % of all cost; every row has the idle cut at 100,000; columns are the window:", caps)
for name, after, summary, redo in (("as assumed: 72,200 after, 23,400 summary", 72171, 23371, 0), ("smaller after: 50,000", 50000, 23371, 0),
                                   ("larger after: 100,000", 100000, 23371, 0), ("dearer summary: 60,000", 72171, 60000, 0),
                                   ("5 requests redone per compaction", 72171, 23371, 5), ("20 requests redone per compaction", 72171, 23371, 20)):
    row = [simulate(cap, 100000, after, summary, redo) for cap in caps]
    print(f"  {name:42}", [pct(real, sim) for real, sim, _ in row], "cuts", [n for *_, n in row])
print("idle cut only, no window:", pct(*simulate(None, 100000, 72171, 23371)[:2]), "at 200,000:", pct(*simulate(None, 200000, 72171, 23371)[:2]))
print("per model, saving as % of that model's own input-side cost, as assumed:")
runs = {cap: simulate(cap, 100000, 72171, 23371) for cap in caps}
for model in sorted(runs[caps[0]][0], key=lambda m: -runs[caps[0]][0][m])[:5]:
    real = runs[caps[0]][0][model]
    print(f"  {model:22} read price {rm({'model': model})}", [round(100 * (real - runs[cap][1][model]) / real, 1) for cap in caps])
