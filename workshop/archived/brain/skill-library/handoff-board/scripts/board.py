"""Handoff overview. Usage: board.py [FOLDER] | board.py selftest"""
import pathlib, re, sys, tempfile, time
def board(folder):
    rows, seen = [], set()
    for f in sorted(pathlib.Path(folder).glob("*.md"), key=lambda p: p.name, reverse=True):
        m = re.search(r"_([0-9a-f]{8})\.md$", f.name)
        sess = m.group(1) if m else f.stem
        step = next((l.strip() for l in f.read_text(encoding="utf8", errors="replace").splitlines() if re.match(r"\s*(1[.)]|next|-)", l, re.I)), "")
        rows.append((f.name, round((time.time() - f.stat().st_mtime) / 3600), sess in seen, step[:90]))
        seen.add(sess)
    return rows
a = sys.argv[1:]
if a == ["selftest"]:
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "2026-01-01_0000_aaaaaaaa.md").write_text("title\n1. old step")
    (d / "2026-01-02_0000_aaaaaaaa.md").write_text("title\n1. new step")
    r = board(d)
    assert r[0][2] is False and r[1][2] is True and r[0][3] == "1. new step"
    print("selftest passed")
else:
    rows = board(a[0] if a else "C:/Autotrade/brain/handoffs")
    print(len(rows), "notes;", sum(r[2] for r in rows), "have a later note from the same session")
    for n, age, old, step in rows[:15]:
        print(f"{age:5d} h {'OLDER ' if old else '      '}{n}  {step}".encode("ascii", "replace").decode())
