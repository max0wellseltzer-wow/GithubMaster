"""Unread brain notes, biggest first, from brain/note_reads.json. Usage: rent.py [TOP=20] | rent.py selftest"""
import json, pathlib, sys
def table(root, reads):
    rows = []
    for sub in ("ideas", "handoffs", "savings"):
        for p in (root / sub).rglob("*.md"):
            rel = p.relative_to(root).as_posix()
            if p.name != "INDEX.md":
                rows.append((reads.get(rel, 0), p.stat().st_size, rel))
    return sorted(rows, key=lambda r: (r[0], -r[1]))
if sys.argv[1:] == ["selftest"]:
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    for s in ("ideas", "handoffs", "savings"):
        (d / s).mkdir()
    (d / "ideas/a.md").write_text("x" * 10)
    (d / "ideas/b.md").write_text("x" * 99)
    t = table(d, {"ideas/a.md": 5})
    assert t[0][2] == "ideas/b.md" and t[1][0] == 5
    print("selftest passed")
else:
    root = next(p for p in [pathlib.Path("C:/Autotrade/brain"), pathlib.Path.cwd() / "brain"] if p.exists())
    rows = table(root, json.loads((root / "note_reads.json").read_text(encoding="utf8")))
    print(len(rows), "notes;", sum(r[0] == 0 for r in rows), "unread")
    for r in rows[:int(sys.argv[1]) if len(sys.argv) > 1 else 20]:
        print(r)
