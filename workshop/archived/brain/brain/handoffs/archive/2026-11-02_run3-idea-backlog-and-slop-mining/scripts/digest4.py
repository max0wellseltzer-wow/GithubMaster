"""Fourth read-only digest: Laptopwork loose text files, first 2000 chars, versions of one family capped at 2; skips files whose first-2400-char hash was in an earlier pass (Phonelegacy/Filemail not here)."""
import os, re, sys, hashlib, collections
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
root = "C:/SLOPOG/filesformerging/Laptopwork"
def fam(name):
    s = os.path.splitext(name)[0].lower()
    s = re.sub(r"[\s_\-]*(v?\d+|\(\d+\)|copy|final|new)$", "", s)
    return re.sub(r"\d+", "#", s)[:40]
cnt = collections.Counter(); seen = set(); recs = []
for dp, dn, fn in os.walk(root):
    for f in sorted(fn):
        fp = os.path.join(dp, f).replace("\\", "/")
        e = os.path.splitext(f)[1].lower()
        if e not in (".md", ".txt", ".py", ".tex", ".tsv", ".json") or "_output" in f.lower(): continue
        try: sz = os.path.getsize(fp)
        except OSError: continue
        if sz < 600: continue
        k = (fam(f), os.path.basename(dp)); cnt[k] += 1
        if cnt[k] > 2: continue
        with open(fp, "rb") as fh: head = fh.read(2000)
        h = hashlib.sha1(head + str(sz).encode()).hexdigest()
        if h in seen: continue
        seen.add(h)
        recs.append(f"FILE {fp} {sz} bytes\n  start: " + " ".join(head.decode("utf8", "replace").split())[:1900])
chunk, size, n = [], 0, 0
for r in recs:
    chunk.append(r); size += len(r)
    if size > 420_000:
        open(f"{OUT}/lap_{n}.txt", "w", encoding="utf8").write("\n".join(chunk)); chunk, size, n = [], 0, n + 1
if chunk: open(f"{OUT}/lap_{n}.txt", "w", encoding="utf8").write("\n".join(chunk)); n += 1
print(len(recs), "records", n, "chunks")
