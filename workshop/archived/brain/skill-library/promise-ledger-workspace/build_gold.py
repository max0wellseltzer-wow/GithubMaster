"""Join blind.jsonl (promise text + split) with hand labels (labels.txt) into gold.jsonl. No tool verdicts here."""
import json
import sys

sys.dont_write_bytecode = True
lab = {}
for ln in open("labels.txt", encoding="utf-8"):
    p = ln.split(None, 3)
    if len(p) >= 3:
        lab[p[0]] = (p[1], int(p[2]), p[3].strip() if len(p) > 3 else "")
with open("gold.jsonl", "w", encoding="utf-8") as out:
    for ln in open("blind.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        g, ev, note = lab[r["id"]]
        r.update(gold=g, evidence_line=ev, note=note)
        out.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(lab), "labels")
