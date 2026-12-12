"""cascade_price.py: price test-gated step-up from bench_queue.jsonl rows: run the cheap model, run the check, on a failure pay for the dearer run too. n=1 per task, sonnet trial 0.
Assumes a perfect executed check at no token cost, which real work does not have: read it as a lower bound on the cascade's cost.
usage: python -B cascade_price.py > ../evidence/cascade_price.txt"""
import json

rows = {}
for l in open("../evidence/bench_queue.jsonl", encoding="utf-8"):
    r = json.loads(l)
    rows[(r["config"], r["trial"], r["task"])] = r
tasks = sorted({k[2] for k in rows if k[0] == "haiku-medium"})
base = cascade = 0.0
print("task, haiku ok, haiku $, haiku sec, sonnet $, sonnet sec")
for t in tasks:
    h, s = rows[("haiku-medium", 0, t)], rows[("sonnet-medium", 0, t)]
    print(t, h["ok"], h["usd"], h["sec"], s["usd"], s["sec"])
    base += s["usd"]
    cascade += h["usd"] + (0 if h["ok"] else s["usd"])
print(f"Sonnet alone ${base:.3f}; Haiku then Sonnet on failure ${cascade:.3f}; saving {100 * (1 - cascade / base):.1f}%; Haiku passed {sum(rows[('haiku-medium', 0, t)]['ok'] for t in tasks)} of {len(tasks)}")
