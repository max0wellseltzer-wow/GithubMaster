import json, pathlib, collections, sys
S = pathlib.Path("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad")
D = pathlib.Path("C:/Autotrade/brain/ideas/2026-11-02_slop-mining")
files = sys.argv[1].split(",")   # e.g. 0,1,2,3,4,5,...
labels = {0: "digest0", 1: "digest1", 2: "digest2", 3: "digest3", 4: "digest4", 5: "ONE_FILE71 first half", 6: "ONE_FILE71 second half", 7: "merged-dump samples",
          8: "zip members 0", 9: "zip members 1", 10: "zip members 2", 11: "digest 2/3 gaps reread", 12: "ONE_FILE71 unread ranges", 13: "merged-dump samples, second set", 14: "Phonelegacy bodies 0", 15: "Phonelegacy bodies 1", 16: "Filemail bodies"}
rows, bad, seen, per = [], 0, set(), collections.Counter()
for n in map(int, files):
    for l in (S / f"mine_{n}.jsonl").read_text(encoding="utf8", errors="replace").splitlines():
        l = l.strip()
        if not l: continue
        try:
            d = json.loads(l); d["idea"]; d["src"]
        except Exception:
            bad += 1; continue
        k = " ".join(str(d["idea"]).lower().split())
        if k in seen: continue
        seen.add(k); d = {"id": f"M{len(rows)+1:03d}", "src": d["src"], "idea": d["idea"], "from": labels[n]}; rows.append(d); per[labels[n]] += 1
with open(D / "ideas.jsonl", "w", encoding="utf8", newline="\n") as f:
    for d in rows: f.write(json.dumps(d, ensure_ascii=False) + "\n")
md = ["| id | source | idea |", "|---|---|---|"] + [f"| {d['id']} | {str(d['src']).replace('|','/')[:160]} | {str(d['idea']).replace('|','/')} |" for d in rows]
old = (D / "README.md").read_text(encoding="utf8")
head = old.split("| id | source | idea |")[0]
note = (sys.argv[2] if len(sys.argv) > 2 else "")
head = head.replace(head.split("\n")[2], f"{len(rows)} ideas listed from `C:\\SLOPOG` (Laptopwork, Filemail.com1, Phonelegacy, Mergeddocuments, Claude8, the zips) by Sonnet extractors, read-only. Nothing is judged, ranked or decided here (Max, 2026-11-02: judging comes later). `ideas.jsonl` has the same rows with their source pass.", 1)
if "## Second pass" not in head and note:
    head = head.rstrip() + "\n\n" + note + "\n\n"
(D / "README.md").write_text(head + "\n".join(md) + "\n", encoding="utf8")
print(len(rows), bad, dict(per))
