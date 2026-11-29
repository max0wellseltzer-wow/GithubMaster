"""Same text in different files. Usage: libdup.py FOLDER | libdup.py selftest"""
import collections as C, hashlib, pathlib, re, sys, tempfile
def dups(folder):
    g = C.defaultdict(list)
    for p in pathlib.Path(folder).rglob("*"):
        if p.is_file() and p.suffix in (".txt", ".md", ".w") and p.stat().st_size < 3e7:
            t = re.sub(r"\s+", "", p.read_text(encoding="utf8", errors="replace")).lower()
            if t:
                g[hashlib.sha256(t.encode()).hexdigest()].append(p)
    return [v for v in g.values() if len(v) > 1]
a = sys.argv[1:]
if a == ["selftest"]:
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "a.txt").write_text("Hello  World")
    (d / "b.txt").write_text("hello\nworld")
    (d / "c.txt").write_text("other")
    assert len(dups(d)) == 1 and len(dups(d)[0]) == 2
    print("selftest passed")
else:
    r = dups(a[0])
    waste = sum(sum(p.stat().st_size for p in v[1:]) for v in r)
    print(len(r), "groups;", round(waste / 1e6, 1), "MB in extra copies")
    for v in r[:10]:
        print([p.name.encode("ascii", "replace").decode() for p in v][:3])
