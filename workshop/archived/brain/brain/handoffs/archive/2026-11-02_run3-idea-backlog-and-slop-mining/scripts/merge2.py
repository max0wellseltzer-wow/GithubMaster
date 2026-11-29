import json, collections, pathlib
S = pathlib.Path("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad")
pool = json.load(open(S / "pool2.json"))
V = collections.defaultdict(dict)
for p in (1, 2):
    for g in "abcde":
        for l in (S / f"outq{p}_{g}.jsonl").read_text(encoding="utf8").splitlines():
            l = l.strip()
            if not l:
                continue
            try:
                d = json.loads(l)
                if isinstance(d.get("id"), int) and 0 <= d["id"] < len(pool) and "info" in d:
                    V[d["id"]][p] = d
            except Exception:
                print("bad", g, l[:60])
rows = []
miss = 0
for i, it in enumerate(pool):
    v = V[i]
    if len(v) < 2:
        miss += 1
    if not v:
        continue
    sc = [x["info"] / (1 + x["cost"]) for x in v.values()]
    rows.append(dict(i=i, key=it["key"], text=it["text"], score=sum(sc) / len(sc), dos=sum(x["verdict"] == "DO" for x in v.values()),
                     verdicts=[x["verdict"] for x in v.values()], info=[x["info"] for x in v.values()], cost=[x["cost"] for x in v.values()],
                     why=[x["why"] for x in v.values()]))
rows.sort(key=lambda r: (-r["score"], -r["dos"], sum(r["cost"])))
json.dump(rows, open(S / "merged2.json", "w"), indent=1)
print(len(rows), "missing a pass", miss, collections.Counter(tuple(sorted(r["verdicts"])) for r in rows))
for r in rows[:35]:
    print(round(r["score"], 2), r["dos"], r["info"], r["cost"], r["key"][:30], "|", r["text"][:150])
