"""Full read-only sweep of every byte of text under C:/SLOPOG (loose files and zip members streamed in memory, never extracted).
Costs no tokens. For each file: bytes, lines, marker hits; keeps up to 40 distinct marker lines per file (evenly thinned) and globally dedupes lines."""
import os, re, sys, json, zipfile, hashlib, io
OUT = sys.argv[1]
MARK = re.compile(r"(open question|unproven|unproved|conjecture|we predict|prediction|falsif|unpursued|not yet (?:tested|verified|checked|run|proved)|"
                  r"to be (?:tested|checked|verified|proved|derived)|could be tested|would test|check whether|verify that|hypothesis|discrepanc|inconsisten|"
                  r"mismatch|contradict|cannot be reproduced|fails? to reproduce|surpris|unexpected|anomal|novel|new result|discovery|counterexample|"
                  r"typed[- ]in|hard-?coded|circular|by construction|true by definition|trivial(?:ly)?)", re.I)
TEXT = {".md", ".txt", ".py", ".tex", ".tsv", ".csv", ".json", ".jsonl", ".log", ".html"}
gseen = set()
out = open(OUT + "/hits.jsonl", "w", encoding="utf8")
stats = open(OUT + "/stats.jsonl", "w", encoding="utf8")
def scan(stream, label, size):
    n = hits = 0; kept = []
    for raw in stream:
        n += 1
        if len(raw) > 4000: raw = raw[:4000]
        line = raw.decode("utf8", "replace") if isinstance(raw, bytes) else raw
        if MARK.search(line):
            hits += 1
            s = " ".join(line.split())[:300]
            h = hashlib.md5(s.lower().encode()).digest()
            if h in gseen or len(s) < 25: continue
            gseen.add(h)
            kept.append((n, s))
    if len(kept) > 40:
        step = len(kept) / 40.0
        kept = [kept[int(i * step)] for i in range(40)]
    for n_, s in kept: out.write(json.dumps({"src": label, "line": n_, "text": s}, ensure_ascii=False) + "\n")
    stats.write(json.dumps({"src": label, "bytes": size, "lines": n, "hits": hits, "kept": len(kept)}) + "\n")
for dp, dn, fn in os.walk("C:/SLOPOG"):
    for f in fn:
        fp = os.path.join(dp, f).replace("\\", "/")
        e = os.path.splitext(f)[1].lower()
        try: sz = os.path.getsize(fp)
        except OSError: continue
        if e in TEXT:
            try:
                with open(fp, "rb") as fh: scan(fh, fp, sz)
            except OSError: pass
        elif e == ".zip":
            try: z = zipfile.ZipFile(fp)
            except Exception: continue
            for i in z.infolist():
                if i.is_dir() or os.path.splitext(i.filename)[1].lower() not in TEXT or i.file_size == 0: continue
                try:
                    with z.open(i) as fh: scan(fh, fp + " :: " + i.filename, i.file_size)
                except Exception: pass
out.close(); stats.close()
print("done", len(gseen), "distinct marker lines")
