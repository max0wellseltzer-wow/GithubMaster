"""Coincidence null: give every promise the OBJECT of another, randomly chosen promise (seeded), keep its position, and
re-run the ledger. Any KEPT now is a coincidental match (or a structural rule that ignores the object). The gold set has
no NOT-KEPT items, so this is the measure of the false-KEPT rate it cannot give.

    python -B null_test.py old|new [turns] [cut]
"""
import importlib.util
import random
import re
import sys
import zlib

sys.dont_write_bytecode = True
which = sys.argv[1]
path = "skill-snapshot/promise_ledger.py" if which == "old" else "../promise-ledger/promise_ledger.py"
spec = importlib.util.spec_from_file_location("pl", path)
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)
if which == "new" and len(sys.argv) > 3 and sys.argv[3] == "no-dash-paren":
    pl.CLAUSE_CUT = re.compile(r"\s(?:because|so that|so|rather than|since|which|while|as soon as)\s", re.I)

pool = []
real = pl.find_promises
for _, kind, text, _x in pl.iter_events("frozen.jsonl"):
    if kind == "text":
        pool += [p["obj"] for p in real(text)]
rng = random.Random(7)
perm = {}


def swapped(text):
    out = real(text)
    for p in out:
        h = zlib.crc32(p["obj"].encode("utf-8"))
        if h not in perm:
            perm[h] = rng.choice(pool)
        p["obj"] = perm[h]
    return out


pl.find_promises = swapped
kw = {}
if which == "new" and len(sys.argv) > 2:
    t, k = (sys.argv[2].split("k") + ["3"])[:2]
    kw = {"turns": int(t), "same_turn_calls": int(k)}
rep = pl.ledger("frozen.jsonl", **kw)
c = rep["counts"]
graded = sum(v for k, v in c.items() if k != "UNCHECKABLE")
rules = {}
for r in rep["rows"]:
    if r["verdict"] == "KEPT":
        m = re.search(r"\[([a-z ]+)\]", r["why"])
        k = m.group(1) if m else "old rule"
        rules[k] = rules.get(k, 0) + 1
print(f"{which} {sys.argv[2:]}: null counts {c}; KEPT share of graded {c.get('KEPT', 0)}/{graded} = "
      f"{c.get('KEPT', 0) / max(1, graded):.2f}; by rule {rules}")
