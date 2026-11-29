"""Repeated word runs across files. Usage: dups.py FOLDER [WORDS] | dups.py selftest"""
import collections as C, pathlib, re, sys, tempfile
SKIP = {"_me", "_archive", "texts", "handoffs"}
def dups(folder, n=12):
    seen = C.defaultdict(set)
    for f in pathlib.Path(folder).rglob("*.md"):
        if SKIP & set(f.parts):
            continue
        w = re.findall(r"[a-z0-9]+", f.read_text(encoding="utf8", errors="replace").lower())
        for i in range(0, max(0, len(w) - n), 4):
            seen[" ".join(w[i:i + n])].add(f.as_posix())
    return sorted(((len(v), k, sorted(v)) for k, v in seen.items() if len(v) > 1), reverse=True)
a = sys.argv[1:]
if a == ["selftest"]:
    d = pathlib.Path(tempfile.mkdtemp())
    t = " ".join(f"word{i}" for i in range(40))
    (d / "a.md").write_text(t)
    (d / "b.md").write_text("intro " * 0 + t)
    (d / "c.md").write_text("nothing shared at all")
    assert dups(d)[0][0] == 2
    print("selftest passed")
else:
    r = dups(a[0], int(a[1]) if len(a) > 1 else 12)
    print(len(r), "repeated runs")
    for c, k, v in r[:12]:
        print(c, k[:70], [x.split("/")[-1] for x in v][:3])
