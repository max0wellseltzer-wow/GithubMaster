"""Notes no other note names. Usage: orphans.py FOLDER | orphans.py selftest"""
import pathlib, sys, tempfile
def orphans(folder):
    fs = [f for f in pathlib.Path(folder).rglob("*.md") if "_archive" not in f.parts and "texts" not in f.parts]
    text = {f: f.read_text(encoding="utf8", errors="replace") for f in fs if f.name != "INDEX.md"}
    out = []
    for f in fs:
        if f.name in ("INDEX.md", "README.md", "CLAUDE.md"):
            continue
        if not any(f.stem in t for g, t in text.items() if g != f):
            out.append(f)
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "a.md").write_text("see b")
    (d / "b.md").write_text("ok")
    assert [x.name for x in orphans(d)] == ["a.md"]
    print("selftest passed")
else:
    r = orphans(a[0])
    print(len(r), "orphans")
    for f in r[:40]:
        print(f.as_posix().encode("ascii", "replace").decode())
