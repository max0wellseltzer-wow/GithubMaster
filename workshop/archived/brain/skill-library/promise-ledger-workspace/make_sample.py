"""Seeded stratified sample of 40 promises from the old tool's ledger; writes a BLIND file (no verdict) and a
sealed verdict file. Also assigns a seeded train(25)/holdout(15) split, stratified by old verdict."""
import json
import random
import sys

sys.dont_write_bytecode = True
rows = json.load(open("iteration-1/old_ledger.json", encoding="utf-8"))["rows"]
rng = random.Random(20261016)
quota = {"KEPT": 16, "NO EVIDENCE": 16, "RELEASED": 8}
pick = []
for v, q in quota.items():
    pool = [r for r in rows if r["verdict"] == v]
    pick += rng.sample(pool, min(q, len(pool)))
rng.shuffle(pick)
split = {}
for v in quota:
    ids = [r["line"] for r in pick if r["verdict"] == v]
    n_hold = round(len(ids) * 15 / 40)
    for k, ln in enumerate(ids):
        split[(ln, v)] = "holdout" if k < n_hold else "train"
with open("blind.jsonl", "w", encoding="utf-8") as fb, open("sealed_old_verdicts.jsonl", "w", encoding="utf-8") as fs:
    for i, r in enumerate(sorted(pick, key=lambda r: r["line"])):
        sid = f"g{i:02d}"
        fb.write(json.dumps({"id": sid, "line": r["line"], "kind": r["kind"], "promise": r["promise"],
                             "split": split[(r["line"], r["verdict"])]}, ensure_ascii=False) + "\n")
        fs.write(json.dumps({"id": sid, "line": r["line"], "promise": r["promise"], "old_verdict": r["verdict"],
                             "why": r["why"]}, ensure_ascii=False) + "\n")
print(len(pick), sum(1 for s in split.values() if s == "holdout"), "holdout")
