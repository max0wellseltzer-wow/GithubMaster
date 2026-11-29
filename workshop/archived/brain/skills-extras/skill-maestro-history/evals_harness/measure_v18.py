"""Measure the two v18 dials on the 58 held-out probes without touching the dial file or the ledger:
M44 thompson_slots = 5 and M45 overlap_edges = yes, each against the live baseline, McNemar on top-3 and on pool@40,
plus the count of distinct skills that appear in any pool (the coverage the Thompson slots are meant to buy)."""
import json
import sys
from math import comb

sys.path.insert(0, r"C:\Users\the user\.claude\skills\skill-maestro")
import maestro as m  # noqa: E402

dials, _ = m.load_dials()
m.apply_dials(dials)
root = m.HERE.parent
st = m.State(m.STATE)
st.append = lambda row: None                       # nothing written
lib = m.Library(root, (), everything=True)
lib.cache_dir = st.d
probes = root / "skill-finder" / "probes_heldout.tsv"


def mcnemar(a: list[int], b: list[int]) -> tuple[int, int, float]:
    wins = sum(1 for x, y in zip(a, b) if y and not x)
    losses = sum(1 for x, y in zip(a, b) if x and not y)
    n = wins + losses
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(0, min(wins, losses) + 1)) / 2 ** n)
    return wins, losses, round(p, 3)


def run(label: str) -> tuple[list[int], list[int]]:
    res = m.evaluate(lib, st, probes)
    det = res.pop("_detail")
    distinct = len({n for d in det for n in d["pool"]})
    top3 = res["vec"]
    pool = [int(bool(set(d["good"]) & set(d["pool"]))) for d in det]
    print(label, json.dumps({k: v for k, v in res.items() if k != "vec"}), "| distinct skills in any pool:", distinct, flush=True)
    return top3, pool


base3, basep = run("BASE      ")
m.THOMPSON_SLOTS = 5
t3, tp = run("M44=5     ")
print("  vs BASE top-3 wins/losses/p", mcnemar(base3, t3), " pool@40 wins/losses/p", mcnemar(basep, tp))
m.THOMPSON_SLOTS = 0
m.OVERLAP_EDGES = True
if hasattr(lib, "_adj"):
    del lib._adj
lib._net_key = None
o3, op = run("M45=yes   ")
print("  vs BASE top-3 wins/losses/p", mcnemar(base3, o3), " pool@40 wins/losses/p", mcnemar(basep, op))
