"""v6b (argv[1] = maestro.py): the network reading no longer penalises skills with no "Pairs with" links.

Bench E07 (2026-10-18): a planted new skill was the finder's #1 and the full-text #1 for its own task, yet fused
8th, because every linked skill collects network points and an unlinked one collects none - so the skills the
Maestro promises never to miss (new ones) were structurally pushed down. Fix (personalized PageRank with a self-loop
on every node without links): a seed with no links keeps its own restart mass instead of being dropped, and a
dangling node keeps the mass that reaches it instead of leaking it."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''        p0 = {n: s / tot for n, s in seeds if n in adj}
        if not p0:''', '''        p0 = {n: s / tot for n, s in seeds}            # an unlinked seed keeps its mass (v6b, bench E07)
        if not p0:''')
rep('''                nb = adj.get(n, ())
                for m in nb:''', '''                nb = adj.get(n, ())
                if not nb:                               # no links: a self-loop, so the mass stays (not leaked)
                    nxt[n] = nxt.get(n, 0.0) + NET_ALPHA * v
                for m in nb:''')
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    nl = Library.__new__(Library)
    nl._adj, nl.duets = {"x": {"y"}, "y": {"x"}}, {}
    ok.append(nl.network([("lone", 0.6), ("x", 0.4)])[0] == "lone")       # bench E07: an unlinked seed is not dropped
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v6b patched")
