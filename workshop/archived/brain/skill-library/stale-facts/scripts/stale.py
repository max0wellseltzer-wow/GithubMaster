"""Old dated lines with numbers or 'now'. Usage: stale.py PATH [DAYS] | stale.py selftest"""
import datetime as dt, pathlib, re, sys, tempfile
D = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
NOW = re.compile(r"\b(now|currently|right now|latest|today|still)\b|\d", re.I)
def stale(path, days=3, today=None):
    today = today or dt.date.today()
    p = pathlib.Path(path)
    files = [p] if p.is_file() else [f for f in p.rglob("*.md") if "_archive" not in f.parts]
    out = []
    for f in files:
        for i, l in enumerate(f.read_text(encoding="utf8", errors="replace").splitlines(), 1):
            m = D.search(l)
            if m and NOW.search(D.sub("", l)):
                try:
                    age = (today - dt.date.fromisoformat(m.group(1))).days
                except ValueError:
                    continue
                if age > days:
                    out.append((age, f, i, l.strip()[:120]))
    return sorted(out, key=lambda x: -x[0])
a = sys.argv[1:]
if a == ["selftest"]:
    p = pathlib.Path(tempfile.mkdtemp()) / "n.md"
    p.write_text("2020-01-01 latest value is 5\n2020-01-01 words\n2030-01-01 now 7\n")
    r = stale(p, 3, dt.date(2026, 1, 1))
    assert len(r) == 1 and r[0][2] == 1
    print("selftest passed")
else:
    r = stale(a[0], int(a[1]) if len(a) > 1 else 3)
    print(len(r), "lines to recheck; oldest:")
    for age, f, i, t in r[:15]:
        print(f"{age:4d} d {f}:{i}  {t}".encode("ascii", "replace").decode())
