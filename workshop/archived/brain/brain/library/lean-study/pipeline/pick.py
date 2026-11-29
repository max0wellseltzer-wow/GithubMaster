"""pick.py: choose the videos to read from search results: each query's most-watched first, so every facet is covered.
usage: python -I pick.py <found.jsonl> <ids_out.txt> <target> [--per-query N]. Keeps 4 to 80 minute videos, skips Shorts and seeds."""
import json, sys
from collections import defaultdict
found, out, target = sys.argv[1], sys.argv[2], int(sys.argv[3])
per = int(sys.argv[sys.argv.index("--per-query") + 1]) if "--per-query" in sys.argv else 5
SEEDS = {"42Y6z9KKRKc", "Uw-SRQbI8HU", "SFh6MMe-XcM", "1kQ_1_QL5Es", "3TwbE7gv6qo", "pwWBcsxEoLk"}
by = defaultdict(list)
for line in open(found, encoding="utf-8"):
    r = json.loads(line)
    if r["id"] in SEEDS or not r.get("dur") or not 240 <= r["dur"] <= 4800:
        continue
    by[r["q"]].append(r)
for v in by.values():
    v.sort(key=lambda r: -(r.get("views") or 0))
chosen, rnd = {}, 0
while len(chosen) < target and rnd < 40:
    for q in by:
        for r in by[q][rnd * per:(rnd + 1) * per]:
            if len(chosen) < target:
                chosen[r["id"]] = r
    rnd += 1
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(chosen) + "\n")
with open(out + ".jsonl", "w", encoding="utf-8") as f:
    for r in chosen.values():
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("queries", len(by), "chosen", len(chosen), "hours", round(sum(r["dur"] for r in chosen.values()) / 3600, 1))
