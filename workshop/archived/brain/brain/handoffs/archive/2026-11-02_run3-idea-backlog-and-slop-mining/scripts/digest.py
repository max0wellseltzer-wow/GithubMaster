"""Read-only digest of SLOP text files: per file path, size, first 500 chars, up to 12 heading-like lines; zips: member names only.
Giant files (over 5 MB) get headings sampled evenly across the file, read in 1 MB blocks."""
import os, hashlib, re, zipfile, json, sys
OUT = sys.argv[1]
ROOTS = ["C:/SLOPOG/filesformerging", "C:/SLOPOG/Claude8", "C:/SLOPOG/Mergeddocuments"]
SKIP_TOP = {"Mathphysicsprotocallsinprogress"}   # Max's originals folder: already read in earlier sweeps
TEXT = {".md", ".txt", ".py", ".tex", ".tsv", ".csv", ".json", ".jsonl", ".log"}
HEAD = re.compile(r"^(#{1,4} .{3,100}|[A-Z][A-Z0-9 _\-:]{8,80}|\*\*[^*]{5,80}\*\*:?|(?:PART|ORDER|MARK|SECTION|CLAIM|FINDING|IDEA)\b.{0,80})\s*$")
seen = set()
recs = []
def heads(text, k):
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if s and HEAD.match(s):
            out.append(s[:110])
            if len(out) >= k: break
    return out
for r in ROOTS:
    for dp, dn, fn in os.walk(r):
        if any(s in dp for s in SKIP_TOP) or "plan_versions" in dp:
            continue
        for f in sorted(fn):
            fp = os.path.join(dp, f).replace("\\", "/")
            e = os.path.splitext(f)[1].lower()
            try: sz = os.path.getsize(fp)
            except OSError: continue
            if e == ".zip":
                try:
                    with zipfile.ZipFile(fp) as z:
                        names = [i.filename for i in z.infolist()][:40]
                        recs.append(f"ZIP {fp} {sz} bytes, {len(z.infolist())} members; first: " + " | ".join(names))
                except Exception as ex:
                    recs.append(f"ZIP {fp} unreadable {ex}")
                continue
            if e not in TEXT or sz == 0:
                continue
            try:
                with open(fp, "rb") as fh:
                    head = fh.read(4096)
                    h = hashlib.sha1(head + str(sz).encode()).hexdigest()
                    if h in seen: continue
                    seen.add(h)
                    txt = head.decode("utf8", "replace")
                    hs = []
                    if sz <= 5_000_000:
                        fh.seek(0)
                        hs = heads(fh.read(400000).decode("utf8", "replace"), 12)
                    else:
                        nblocks = 14
                        for b in range(nblocks):
                            fh.seek(int(sz * b / nblocks))
                            blk = fh.read(60000).decode("utf8", "replace")
                            hs += heads(blk, 3)
            except OSError:
                continue
            first = " ".join(txt[:500].split())
            recs.append(f"FILE {fp} {sz} bytes\n  start: {first}\n  heads: " + " || ".join(hs))
# split into chunks of about 420 KB
chunk, size, n = [], 0, 0
os.makedirs(OUT, exist_ok=True)
for rec in recs:
    chunk.append(rec); size += len(rec)
    if size > 420_000:
        open(f"{OUT}/d{n:02d}.txt", "w", encoding="utf8").write("\n".join(chunk)); chunk, size, n = [], 0, n + 1
if chunk: open(f"{OUT}/d{n:02d}.txt", "w", encoding="utf8").write("\n".join(chunk)); n += 1
print(len(recs), "records", n, "chunks")
