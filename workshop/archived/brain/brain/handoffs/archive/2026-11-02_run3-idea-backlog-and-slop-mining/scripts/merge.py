import json, glob, collections, pathlib
S = pathlib.Path("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad")
pool = json.load(open(S / "pool.json"))
files = {1: ["out1_a", "out1_b2", "out1_c2", "out1_d", "out1_e", "out1_f"], 2: ["out2_a", "out2_b", "out2_c", "out2_d", "out2_e", "out2_f"]}
V = collections.defaultdict(dict)
for p, fs in files.items():
    for f in fs:
        for l in (S / (f + ".jsonl")).read_text(encoding="utf8").splitlines():
            if l.strip():
                try:
                    d = json.loads(l)
                    V[d["id"]][p] = d
                except Exception:
                    print("bad", f)
rows = []
for i, it in enumerate(pool):
    v = V[i]
    if len(v) < 2:
        print("missing pass", i, list(v))
    sc = [x["info"] / (1 + x["cost"]) for x in v.values()]
    dos = sum(x["verdict"] == "DO" for x in v.values())
    rows.append(dict(i=i, key=it["key"], text=it["text"], score=sum(sc) / len(sc), dos=dos,
                     verdicts=[x["verdict"] for x in v.values()], info=[x["info"] for x in v.values()],
                     cost=[x["cost"] for x in v.values()], why=[x["why"] for x in v.values()]))
rows.sort(key=lambda r: (-r["score"], -r["dos"]))
json.dump(rows, open(S / "merged.json", "w"), indent=1)
print(len(rows), collections.Counter(tuple(sorted(r["verdicts"])) for r in rows))
for r in rows[:30]:
    print(round(r["score"], 2), r["dos"], r["key"], r["text"][:110].replace("\n", " "))
