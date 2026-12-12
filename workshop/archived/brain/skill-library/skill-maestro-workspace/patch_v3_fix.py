import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")
a = '''            hits = self.search(q, depth)
            for r in hits:
                if r.get("pin"):
                    rows.setdefault(r["name"], {**r, "via_q": []})["pin"] = r["pin"]
            add(vname, [r["name"] for r in hits])'''
b = '''            hits = self.search(q, depth)
            add(vname, [r["name"] for r in hits])
            for r in hits:
                if r.get("pin") and r["name"] in rows:
                    rows[r["name"]]["pin"] = r["pin"]'''
assert t.count(a) == 1
p.write_text(t.replace(a, b), encoding="utf-8", newline="\n")
print("fixed")
