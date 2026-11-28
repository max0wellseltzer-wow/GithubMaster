"""bookretry.py: one slow second pass for books that got nothing, looking only for a description.
usage: python -I bookretry.py <books_dir>"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
from bookpull import description
d = sys.argv[1]
idx = os.path.join(d, "_index.tsv")
rows = [l.rstrip("\n").split("\t") for l in open(idx, encoding="utf-8")]
got = 0
for r in rows:
    if r[2] == "NOTHING":
        time.sleep(3)
        body, src = description(r[5], r[6])
        if body:
            open(os.path.join(d, r[0] + ".txt"), "w", encoding="utf-8").write(body)
            r[2], r[3] = "DESCRIPTION", str(len(body))
            r[8] = src if r[8] == "-" else r[8]
            got += 1
with open(idx, "w", encoding="utf-8") as f:
    for r in rows:
        f.write("\t".join(r) + "\n")
c = {}
for r in rows:
    c[r[2]] = c.get(r[2], 0) + 1
print("got", got, c)
print("still nothing:", "; ".join(r[5][:32] for r in rows if r[2] == "NOTHING")[:400])
