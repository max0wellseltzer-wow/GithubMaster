import json, re, random, pathlib, sys
sys.path.insert(0, "C:/Autotrade/plans")
import plans_in_use as P
S = pathlib.Path("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad")
root = pathlib.Path("C:/Autotrade")
soup = root / "brain/ideas/2026-11-01_primordial-soup"
plan_ids = set(re.findall(r"\b[A-Z]{1,4}-?\d{2,4}\b", P._plan_text(root)))
pool = []
for ln in (soup / "REACTOR_REGISTER.md").read_text(encoding="utf8").splitlines():
    m = P._ID_DEF.match(ln)
    if m and m.group(1) not in plan_ids:
        pool.append({"key": "REG:" + m.group(1), "text": ln.strip("| ").replace("|", ";")[:600]})
nreg = len(pool)
for l in (soup / "ledger.jsonl").read_text(encoding="utf8").splitlines():
    if l.strip():
        d = json.loads(l)
        if d.get("fate") == "kept":
            pool.append({"key": "SOUP:" + d["name"], "text": f"{d['name']}: {d['d']} (works on: {d.get('object','')})"[:600]})
nsoup = len(pool) - nreg
fm = (soup / "FOR_MAX_corpus_findings.md").read_text(encoding="utf8")
for m in re.finditer(r"^(\d+)\. (.+)$", fm, re.M):
    pool.append({"key": "FIND:" + m.group(1), "text": "Corpus finding (check by read-only recompute): " + m.group(2)[:600]})
print(nreg, nsoup, len(pool) - nreg - nsoup)
json.dump(pool, open(S / "pool.json", "w"), indent=0)
for p in (1, 2):
    order = list(range(len(pool)))
    random.Random(p).shuffle(order)
    (S / f"p{p}").mkdir(exist_ok=True)
    nb = 0
    for j in range(0, len(order), 12):
        with open(S / f"p{p}/b{nb:02d}.jsonl", "w", encoding="utf8", newline="\n") as f:
            for i in order[j:j + 12]:
                f.write(json.dumps({"id": i, "idea": pool[i]["text"]}) + "\n")
        nb += 1
    print("pass", p, nb, "batches")
