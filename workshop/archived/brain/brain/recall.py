"""Pattern completion: a partial cue recalls the whole engram. ask.py finds the passages the words hit; this spreads that
activation two hops along the connectome (notes that point at each other, and notes sessions open together) and prints the
notes the words never reached. In CA3 a few cue cells re-ignite the full memory through recurrent synapses; the danger is
over-completion, where a hub lights up everything, so each hop is divided by the square root of the sender's degree
(the inhibition). Reads only. Usage: python -I -B brain/recall.py [-n N] WORDS...   (recall.py --selftest)
"""
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import ask            # noqa: E402  (brain/ask.py: the cue)
import connectome     # noqa: E402  (brain/connectome.py: the recurrent synapses)

HOP = 0.5
HOPS = 2


def graph(edges, pair=None):
    """Undirected weighted neighbours over notes only (.md/.txt sources and targets)."""
    nb = defaultdict(dict)
    notes = set(edges)
    for s, ts in edges.items():
        for t in ts:
            if connectome._kind(t) in connectome.OK:
                b = connectome._bare(t)
                if b in notes and b != s:
                    nb[s][b] = max(nb[s].get(b, 0), 1.0)
                    nb[b][s] = max(nb[b].get(s, 0), 1.0)
    for (a, b), n in (pair or {}).items():
        if n >= 2 and a in notes and b in notes:
            w = min(1.0, n / 3)
            nb[a][b] = max(nb[a].get(b, 0), w)
            nb[b][a] = max(nb[b].get(a, 0), w)
    return nb


def spread(seed, nb, hops=HOPS):
    """seed: {note: activation}. Returns ({note: activation}, {note: strongest sender})."""
    act, via, frontier = dict(seed), {}, dict(seed)
    for _ in range(hops):
        nxt = defaultdict(float)
        for n, a in frontier.items():
            deg = len(nb.get(n, {})) or 1
            for m, w in nb.get(n, {}).items():
                gain = a * w * HOP / math.sqrt(deg)
                if gain > nxt[m]:
                    nxt[m] = gain
                    via[m] = n if m not in act or gain > act.get(m, 0) else via.get(m, n)
        frontier = {}
        for m, g in nxt.items():
            if g > act.get(m, 0):
                act[m] = g
                frontier[m] = g
    return act, via


def recall(words, passages, edges, pair=None, top=5):
    hits = ask.search(words, passages, top=20)
    seed = {}
    for c, p in hits:
        seed[p["f"]] = max(seed.get(p["f"], 0), c)
    act, via = spread(seed, graph(edges, pair))
    recalled = sorted(((a, n) for n, a in act.items() if n not in seed), reverse=True)[:top]
    return hits[:top], [(round(a, 2), n, via.get(n, "")) for a, n in recalled]


def selftest():
    ps = [dict(f="ideas/a.md", l=1, s=ask.stems("zorblax quantum ledger"), t="cue")]
    edges = {"ideas/a.md": {"ideas/b.md", "_lineage.md"}, "_lineage.md": {f"ideas/x{i}.md" for i in range(20)}, "ideas/b.md": {"ideas/c.md"}}
    for i in range(20):
        edges[f"ideas/x{i}.md"] = set()
    edges["ideas/c.md"] = set()
    hits, rec = recall("zorblax quantum ledger", ps, edges)
    assert hits[0][1]["f"] == "ideas/a.md"
    names = [n for _, n, _ in rec]
    assert names[0] == "ideas/b.md" and names.index("ideas/c.md") < names.index("ideas/x0.md") if "ideas/x0.md" in names else True, rec
    assert rec[0][2] == "ideas/a.md" and all(n != "ideas/a.md" for n in names), rec
    hub_gain = next(a for a, n, _ in rec if n == "_lineage.md")
    b_gain = rec[0][0]
    assert b_gain == hub_gain, rec            # same hop from the same sender: equal
    far = [a for a, n, _ in rec if n.startswith("ideas/x")]
    assert not far or far[0] < 0.1, rec       # the hub's 20 children barely light: inhibition by degree
    _, rec2 = recall("zorblax quantum ledger", ps, edges, pair={("ideas/a.md", "ideas/x7.md"): 3})
    assert [n for _, n, _ in rec2][:2].count("ideas/x7.md") == 1, rec2   # a functional link recalls what no path names
    print("selftest ok")


def main(a):
    if a == ["--selftest"]:
        return selftest()
    top = 5
    if a[:1] == ["-n"]:
        top, a = int(a[1]), a[2:]
    if not a:
        print(__doc__)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    edges = connectome.build(ROOT)
    _, pair = connectome.functional(ROOT)
    hits, rec = recall(" ".join(a), ask.load(), edges, pair, top)
    print("CUE        (what the words hit)")
    for c, p in hits:
        print(f"  {c:4}  brain/{p['f']}:{p['l']}  {p['t'][:100]}")
    print("RECALLED   (what the engram holds that the words never reached; via = the note that carried the activation)")
    for a_, n, v in rec:
        print(f"  {a_:4}  brain/{n}  via {v}")
    if not hits:
        print("  nothing: the cue hit no passage")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
