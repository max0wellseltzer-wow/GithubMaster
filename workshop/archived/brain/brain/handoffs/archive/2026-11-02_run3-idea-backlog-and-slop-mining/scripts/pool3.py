import json, random, pathlib
S = pathlib.Path("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad")
rows = [json.loads(l) for l in open("C:/Autotrade/brain/ideas/2026-11-02_slop-mining/ideas.jsonl", encoding="utf8") if l.strip()]
json.dump(rows, open(S / "pool3.json", "w"), indent=0)
for p in (1, 2):
    order = list(range(len(rows)))
    random.Random(30 + p).shuffle(order)
    (S / f"r{p}").mkdir(exist_ok=True)
    nb = 0
    for j in range(0, len(order), 12):
        with open(S / f"r{p}/b{nb:03d}.jsonl", "w", encoding="utf8", newline="\n") as f:
            for i in order[j:j + 12]:
                f.write(json.dumps({"id": i, "idea": str(rows[i]["idea"])[:500]}, ensure_ascii=False) + "\n")
        nb += 1
    print("pass", p, nb, "batches")
