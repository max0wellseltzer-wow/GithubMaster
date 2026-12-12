import json, random, pathlib, glob
S = pathlib.Path("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad")
pool = []
seen = set()
for f in sorted(glob.glob(str(S / "ex_*.jsonl"))):
    for l in open(f, encoding="utf8"):
        l = l.strip()
        if not l:
            continue
        try:
            d = json.loads(l)
        except Exception:
            print("bad line", f, l[:80]); continue
        t = d["idea"].strip()
        if t.lower() in seen:
            continue
        seen.add(t.lower())
        pool.append({"key": "EX:" + pathlib.Path(f).stem + ":" + str(d.get("src", ""))[:60], "text": t[:500]})
json.dump(pool, open(S / "pool2.json", "w"), indent=0)
print(len(pool))
for p in (1, 2):
    order = list(range(len(pool)))
    random.Random(10 + p).shuffle(order)
    (S / f"q{p}").mkdir(exist_ok=True)
    nb = 0
    for j in range(0, len(order), 12):
        with open(S / f"q{p}/b{nb:02d}.jsonl", "w", encoding="utf8", newline="\n") as fh:
            for i in order[j:j + 12]:
                fh.write(json.dumps({"id": i, "idea": pool[i]["text"]}) + "\n")
        nb += 1
    print("pass", p, nb, "batches")
