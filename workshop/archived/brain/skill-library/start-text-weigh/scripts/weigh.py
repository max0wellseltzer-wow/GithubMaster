"""Weigh text files. Usage: weigh.py FILE... | weigh.py selftest"""
import os, sys, tempfile
def weigh(paths):
    rows = []
    for p in paths:
        with open(p, encoding="utf8", errors="replace") as f:
            ls = f.read().split("\n")
        n = sum(len(x.encode("utf8")) + 1 for x in ls)
        rows.append((n, n // 4, len(ls), max(len(x) for x in ls), p))
    return sorted(rows, reverse=True)
a = sys.argv[1:]
if a == ["selftest"]:
    p = os.path.join(tempfile.mkdtemp(), "x")
    open(p, "w").write("abc\ndefgh")
    assert weigh([p])[0][2:4] == (2, 5)
    print("selftest passed")
else:
    rows = weigh(a)
    for r in rows:
        print(f"{r[0]:8d} B  ~{r[1]:6d} tok  {r[2]:5d} lines  longest {r[3]:5d}  {r[4]}")
    print(f"total ~{sum(r[1] for r in rows)} tokens")
