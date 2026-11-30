"""Third read-only digest: (a) ONE_FILE71 unread ranges, (b) new-offset samples of the biggest dumps, (c) first 2400 chars of Phonelegacy and Filemail files, versions of one family capped at 3."""
import os, re, sys, hashlib, collections
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
# (a): slice of the file the second-half extractor did not read (its lines 1100-1946, 2330-2460, 2574-2945)
src = open("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad/dig2/one_1.txt", encoding="utf8").read().splitlines()
body = src[1:]
parts = []
for a, b in ((1100, 1946), (2330, 2460), (2574, 2945)):
    parts.append(f"--- one_1 lines {a}-{b}")
    parts += [l[:400] for l in body[a - 1:b]]
open(f"{OUT}/one_gap.txt", "w", encoding="utf8").write("FILE THE_MATHEMATICS_ONE_FILE71.md (second half; line numbers are within that half)\n" + "\n".join(parts))
# (b)
big = []
for dp, dn, fn in os.walk("C:/SLOPOG/Mergeddocuments"):
    for f in fn:
        fp = os.path.join(dp, f).replace("\\", "/")
        if os.path.getsize(fp) > 5_000_000: big.append(fp)
recs = []
for fp in sorted(big, key=os.path.getsize):
    sz = os.path.getsize(fp); k = 30
    rec = [f"FILE {fp} {sz} bytes; {k} samples of 1500 characters at new offsets"]
    with open(fp, "rb") as fh:
        for b in range(k):
            off = int(sz * (b + 0.17) / k)
            fh.seek(off)
            rec.append(f"  @{off}: " + " ".join(fh.read(1500).decode("utf8", "replace").split())[:1300])
    recs.append("\n".join(rec))
chunk, size, n = [], 0, 0
for r in recs:
    chunk.append(r); size += len(r)
    if size > 380_000:
        open(f"{OUT}/dump2_{n}.txt", "w", encoding="utf8").write("\n".join(chunk)); chunk, size, n = [], 0, n + 1
if chunk: open(f"{OUT}/dump2_{n}.txt", "w", encoding="utf8").write("\n".join(chunk))
# (c)
def fam(name):
    s = os.path.splitext(name)[0].lower()
    s = re.sub(r"[\s_\-]*(v?\d+|\(\d+\)|copy|final|new)$", "", s)
    return re.sub(r"\d+", "#", s)[:40]
for label, root in (("phone", "C:/SLOPOG/filesformerging/Phonelegacy"), ("filemail", "C:/SLOPOG/filesformerging/Filemail.com1 - Filesformerging")):
    cnt = collections.Counter(); seen = set(); recs = []
    for dp, dn, fn in os.walk(root):
        for f in sorted(fn):
            fp = os.path.join(dp, f).replace("\\", "/")
            e = os.path.splitext(f)[1].lower()
            if e not in (".md", ".txt", ".py", ".tex", ".tsv", ".json"): continue
            try: sz = os.path.getsize(fp)
            except OSError: continue
            if sz < 300: continue
            k = (fam(f), os.path.basename(dp))
            cnt[k] += 1
            if cnt[k] > 3: continue
            with open(fp, "rb") as fh: head = fh.read(2400)
            h = hashlib.sha1(head + str(sz).encode()).hexdigest()
            if h in seen: continue
            seen.add(h)
            recs.append(f"FILE {fp} {sz} bytes (family count so far {cnt[k]})\n  start: " + " ".join(head.decode("utf8", "replace").split())[:2300])
    chunk, size, n = [], 0, 0
    for r in recs:
        chunk.append(r); size += len(r)
        if size > 420_000:
            open(f"{OUT}/{label}_{n}.txt", "w", encoding="utf8").write("\n".join(chunk)); chunk, size, n = [], 0, n + 1
    if chunk: open(f"{OUT}/{label}_{n}.txt", "w", encoding="utf8").write("\n".join(chunk))
    print(label, len(recs), "records")
