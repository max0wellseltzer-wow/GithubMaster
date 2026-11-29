"""Second read-only digest: (a) THE_MATHEMATICS_ONE_FILE71.md in two halves, (b) deep samples of the big merged dumps,
(c) members of every SLOP zip, read in memory (never extracted): unique by CRC and not already seen as a loose file."""
import os, re, sys, zipfile, hashlib, json
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
# (a)
p = "C:/SLOPOG/filesformerging/Laptopwork/THE_MATHEMATICS_ONE_FILE71.md"
lines = open(p, encoding="utf8", errors="replace").read().splitlines()
half = len(lines) // 2
for i, part in enumerate((lines[:half], lines[half:])):
    open(f"{OUT}/one_{i}.txt", "w", encoding="utf8").write(f"FILE {p} lines {i*half+1}-{i*half+len(part)}\n" + "\n".join(l[:400] for l in part))
# (b)
big = []
for dp, dn, fn in os.walk("C:/SLOPOG/Mergeddocuments"):
    for f in fn:
        fp = os.path.join(dp, f).replace("\\", "/")
        if os.path.getsize(fp) > 1_000_000: big.append(fp)
big.sort(key=lambda x: os.path.getsize(x))
recs = []
for fp in big:
    sz = os.path.getsize(fp); k = 24
    rec = [f"FILE {fp} {sz} bytes; {k} samples of 2200 characters at even offsets"]
    with open(fp, "rb") as fh:
        for b in range(k):
            fh.seek(int(sz * (b + 0.5) / k))
            rec.append(f"  @{int(sz*(b+0.5)/k)}: " + " ".join(fh.read(2200).decode("utf8", "replace").split())[:1800])
    recs.append("\n".join(rec))
chunk, size, n = [], 0, 0
for r in recs:
    chunk.append(r); size += len(r)
    if size > 400_000:
        open(f"{OUT}/dump_{n}.txt", "w", encoding="utf8").write("\n".join(chunk)); chunk, size, n = [], 0, n + 1
if chunk: open(f"{OUT}/dump_{n}.txt", "w", encoding="utf8").write("\n".join(chunk)); n += 1
# (c)
TEXT = {".md", ".txt", ".py", ".tex", ".tsv", ".csv", ".json", ".jsonl", ".log"}
seen = set(); zrecs = []; nz = nm = 0
for dp, dn, fn in os.walk("C:/SLOPOG"):
    for f in fn:
        if f.lower().endswith(".zip"):
            fp = os.path.join(dp, f).replace("\\", "/")
            try: z = zipfile.ZipFile(fp)
            except Exception: continue
            nz += 1
            for i in z.infolist():
                e = os.path.splitext(i.filename)[1].lower()
                if i.is_dir() or e not in TEXT or i.file_size == 0 or i.file_size > 30_000_000: continue
                key = (i.CRC, i.file_size)
                if key in seen: continue
                seen.add(key); nm += 1
                try:
                    with z.open(i) as fh: head = fh.read(500).decode("utf8", "replace")
                except Exception: continue
                zrecs.append(f"ZIPFILE {fp} :: {i.filename} {i.file_size} bytes\n  start: {' '.join(head.split())[:450]}")
chunk, size, n = [], 0, 0
for r in zrecs:
    chunk.append(r); size += len(r)
    if size > 420_000:
        open(f"{OUT}/zip_{n}.txt", "w", encoding="utf8").write("\n".join(chunk)); chunk, size, n = [], 0, n + 1
if chunk: open(f"{OUT}/zip_{n}.txt", "w", encoding="utf8").write("\n".join(chunk)); n += 1
print("zips", nz, "unique text members", nm, "zip chunks", n)
