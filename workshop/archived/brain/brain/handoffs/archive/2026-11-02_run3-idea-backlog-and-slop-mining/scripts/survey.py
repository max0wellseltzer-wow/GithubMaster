import os, collections, json, sys
roots = ["C:/SLOPOG/filesformerging", "C:/SLOPOG/Claude8", "C:/SLOPOG/Mergeddocuments"]
res = {}
ext = collections.Counter()
for r in roots:
    for top in sorted(os.listdir(r)):
        p = os.path.join(r, top)
        n = sz = 0; tn = ts = 0; zips = []
        if os.path.isfile(p):
            walk = [("", [], [top])]; base = r
        else:
            walk = list(os.walk(p)); base = None
        for dp, dn, fn in walk:
            for f in fn:
                fp = os.path.join(dp if base is None else r, f)
                try: s = os.path.getsize(fp)
                except OSError: continue
                n += 1; sz += s
                e = os.path.splitext(f)[1].lower()
                ext[e] += s
                if e in (".md", ".txt", ".py", ".json", ".jsonl", ".tsv", ".csv", ".log"):
                    tn += 1; ts += s
                if e == ".zip": zips.append((fp, s))
        res[r.split("/")[-1] + "/" + top] = dict(files=n, mb=round(sz / 1e6, 1), textfiles=tn, textmb=round(ts / 1e6, 1), zips=len(zips))
json.dump(res, open(sys.argv[1], "w"), indent=0)
for k, v in sorted(res.items(), key=lambda kv: -kv[1]["mb"])[:40]: print(k, v)
print({k: round(v / 1e6) for k, v in ext.most_common(10)})
