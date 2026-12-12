"""Forecast ledger. Usage: brier.py add BOOK Q P | resolve BOOK ID 0/1 | score BOOK | selftest"""
import json, os, sys, tempfile, time
def load(b):
    return [json.loads(x) for x in open(b, encoding="utf8")] if os.path.exists(b) else []
def save(b, rows):
    with open(b, "w", encoding="utf8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
def add(b, q, p):
    rows = load(b)
    rows.append(dict(id=len(rows) + 1, q=q, p=float(p), at=time.strftime("%Y-%m-%dT%H:%M:%S"), y=None))
    save(b, rows)
    return len(rows)
def resolve(b, i, y):
    rows = load(b)
    rows[int(i) - 1]["y"] = int(y)
    save(b, rows)
def score(b):
    done = [r for r in load(b) if r["y"] is not None]
    if not done:
        return None, {}
    buckets = {}
    for r in done:
        buckets.setdefault(min(int(r["p"] * 5), 4), []).append(r)
    table = {f"{k * 20}-{k * 20 + 20}%": (len(v), round(sum(x["y"] for x in v) / len(v), 2)) for k, v in sorted(buckets.items())}
    return sum((r["p"] - r["y"]) ** 2 for r in done) / len(done), table
a = sys.argv[1:]
if a == ["selftest"]:
    b = os.path.join(tempfile.mkdtemp(), "b.jsonl")
    resolve(b, add(b, "x", 0.5), 1)
    assert score(b)[0] == 0.25
    resolve(b, add(b, "y", 1.0), 1)
    assert score(b)[0] == 0.125
    print("selftest passed")
elif a[0] == "add":
    print("id", add(*a[1:]))
elif a[0] == "resolve":
    resolve(*a[1:])
else:
    print(score(a[1]))
