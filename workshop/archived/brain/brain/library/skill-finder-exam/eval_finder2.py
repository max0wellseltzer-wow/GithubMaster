"""Second look at the finder: does past usage help? Leave one session out, so a session's usage never helps itself.

Usage: eval_finder2.py PAIRS.json   Prints totals only. The holdout of eval_finder.py was already seen once, so this
is a selection result, not a clean test: a candidate must beat the old finder clearly to ship.
"""
import collections, importlib.util as u, json, math, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
s = u.spec_from_file_location("find", HERE.parents[2] / ".claude/skills/librarian/find.py")
F = u.module_from_spec(s)
s.loader.exec_module(F)
docs = F.load_index()
pairs = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf8"))


def old(q):
    want = set(F.stems(q))
    hits = [(3 * len(want & set(d["name_st"])) + len(want & set(d["desc_st"])), d["name"]) for d in docs]
    return [n for sc, n in sorted([h for h in hits if h[0]], key=lambda h: (-h[0], h[1]))]


def bm25(q):
    return [d["name"] for _, d in F.rank_bm25(q, docs)]


def fuse(lists, prior=None, w=0.01):
    sc = collections.Counter()
    for names in lists:
        for r, n in enumerate(names, 1):
            sc[n] += 1 / (60 + r)
    if prior:
        for n in sc:
            sc[n] += w * math.log(1 + prior[n])
    return [n for n, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))]


cache = {p["q"]: (old(p["q"]), bm25(p["q"])) for p in pairs}
METHODS = {
    "old": lambda q, pr: cache[q][0],
    "bm25": lambda q, pr: cache[q][1],
    "fusion": lambda q, pr: fuse(cache[q]),
    "old+usage": lambda q, pr: fuse([cache[q][0]], pr),
    "fusion+usage": lambda q, pr: fuse(cache[q], pr),
}


def score(ps, label):
    out = {}
    for name, fn in METHODS.items():
        t1 = t3 = t8 = 0
        rr = 0.0
        for p in ps:
            prior = collections.Counter(x["skill"] for x in pairs if x["sess"] != p["sess"])
            names = fn(p["q"], prior)
            r = names.index(p["skill"]) + 1 if p["skill"] in names else None
            t1 += r == 1
            t3 += bool(r and r <= 3)
            t8 += bool(r and r <= 8)
            rr += 1 / r if r else 0
        out[name] = dict(top1=t1, top3=t3, top8=t8, mrr=round(rr / len(ps), 3))
    print(label, "n =", len(ps))
    for k, v in out.items():
        print(f"  {k:14s} {v}")
    return out


res = dict(all=score(pairs, "all"), no_maestro=score([p for p in pairs if p["skill"] != "skill-maestro"], "without skill-maestro"))
(HERE / "results2.json").write_text(json.dumps(res, indent=1), encoding="utf8")
