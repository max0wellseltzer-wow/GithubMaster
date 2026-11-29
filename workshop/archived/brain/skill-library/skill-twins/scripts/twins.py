"""Skill pairs with similar descriptions. Usage: twins.py [LIB] [MIN] [TOP] | twins.py selftest"""
import collections as C, math, pathlib, re, sys
def words(t):
    return {w[:6] for w in re.findall(r"[a-z]{4,}", t.lower())}
def twins(docs, thr=0.45):
    df = C.Counter(w for v in docs.values() for w in v)
    n = len(docs)
    idf = {w: math.log(1 + n / c) for w, c in df.items()}
    post = C.defaultdict(list)
    for k, v in docs.items():
        for w in v:
            if df[w] <= max(40, n // 40):
                post[w].append(k)
    cand = C.Counter()
    for w, ks in post.items():
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                cand[tuple(sorted((a, b)))] += 1
    out = []
    for (a, b), c in cand.items():
        if c >= 3:
            i, u = docs[a] & docs[b], docs[a] | docs[b]
            s = sum(idf[w] for w in i) / sum(idf[w] for w in u)
            if s >= thr:
                out.append((round(s, 2), a, b))
    return sorted(out, reverse=True)
a = sys.argv[1:]
if a == ["selftest"]:
    d = {"a": words("alpha bravo charlie delta echo foxtrot"), "b": words("alpha bravo charlie delta echo golfer"), "c": words("zebra yankee xray whisky victor uniform")}
    r = twins(d, 0.3)
    assert r and r[0][1:] == ("a", "b") and len(r) == 1
    print("selftest passed")
else:
    lib = pathlib.Path(a[0] if a else "C:/Autotrade/skill-library")
    docs = {}
    for p in lib.glob("*/SKILL.md"):
        m = re.search(r"^description:\s*(.+)$", p.read_text(encoding="utf8", errors="replace")[:3000], re.M)
        if m:
            docs[p.parent.name] = words(m.group(1))
    r = twins(docs, float(a[1]) if len(a) > 1 else 0.45)
    print(len(docs), "skills;", len(r), "pairs")
    for x in r[:int(a[2]) if len(a) > 2 else 25]:
        print(x)
