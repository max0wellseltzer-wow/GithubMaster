#!/usr/bin/env python3
"""corpus.py: prepare a large text corpus for an indra memory build.
Splits files into documents, removes exact duplicates, clusters versions (>=60% 5-word-shingle overlap; latest = representative),
and writes reading batches sized for sequential reading passes.
Usage: python3 corpus.py OUTDIR FILE [FILE...] [--split REGEX] [--batch 34000]
Outputs in OUTDIR: docs/NNN_slug.(md|py), index.tsv, clusters.tsv, manifests/batchN.txt, stats.txt"""
import argparse, os, re, hashlib
ap=argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("files",nargs="+")
ap.add_argument("--split",default=r"\n\s*-{3}\s*\nNew file|\nNew file",help="regex between documents inside one file")
ap.add_argument("--batch",type=int,default=34000,help="tokens per reader batch")
a=ap.parse_args()
try:
    import tiktoken; enc=tiktoken.get_encoding("o200k_base"); ntok=lambda s: len(enc.encode(s))
except Exception: ntok=lambda s: len(s)//4
os.makedirs(f"{a.out}/docs",exist_ok=True); os.makedirs(f"{a.out}/manifests",exist_ok=True)
docs=[]
for f in a.files:
    for p in re.split(a.split, open(f,encoding="utf-8",errors="replace").read()):
        p=p.strip("\n")
        if not p.strip(): continue
        code=p.lstrip().startswith(('"""',"#!","import ","from ","def ","class "))
        m=None if code else re.search(r"^#\s+(.+)$",p,re.M)
        title=(m.group(1) if m else p.strip().split("\n")[0].strip('"# '))[:90]
        n=len(docs)+1; slug=re.sub(r"[^a-z0-9]+","_",title.lower())[:50].strip("_") or "untitled"
        path=f"{a.out}/docs/{n:03d}_{slug}.{'py' if code else 'md'}"; open(path,"w").write(p+"\n")
        docs.append(dict(id=f"{n:03d}",path=path,src=os.path.basename(f),kind="py" if code else "md",tok=ntok(p),title=title,text=p))
words=lambda s: re.sub(r"\s+"," ",s).split()
S={d["id"]:{tuple(w[i:i+5]) for w in [words(d["text"])] for i in range(max(1,len(w)-4))} for d in docs}
par={d["id"]:d["id"] for d in docs}
def root(i):
    r=i
    while par[r]!=r: r=par[r]
    while par[i]!=r: par[i],i=r,par[i]
    return r
seen={}
for d in docs:
    h=hashlib.md5(" ".join(words(d["text"])).encode()).hexdigest()
    if h in seen: par[root(d["id"])]=root(seen[h])
    else: seen[h]=d["id"]
ids=[d["id"] for d in docs]
for x in range(len(ids)):
    for y in range(x+1,len(ids)):
        A,B=S[ids[x]],S[ids[y]]
        if root(ids[x])!=root(ids[y]) and A and B and len(A&B)/len(A|B)>=0.6: par[root(ids[x])]=root(ids[y])
cl={}
for i in ids: cl.setdefault(root(i),[]).append(i)
D={d["id"]:d for d in docs}; reps=sorted(max(m) for m in cl.values())
with open(f"{a.out}/index.tsv","w") as o:
    o.write("id\tsource\tkind\ttokens\ttitle\n"); [o.write(f"{d['id']}\t{d['src']}\t{d['kind']}\t{d['tok']}\t{d['title']}\n") for d in docs]
with open(f"{a.out}/clusters.tsv","w") as o:
    o.write("rep\tversions\ttokens\tkind\ttitle\n")
    for m in sorted(cl.values(),key=min): r=max(m); o.write(f"{r}\t{','.join(sorted(m))}\t{D[r]['tok']}\t{D[r]['kind']}\t{D[r]['title']}\n")
B=[]; 
for kind,cap in (("md",a.batch),("py",a.batch*1.6)):
    cur=[]; t=0
    for r in [r for r in reps if D[r]["kind"]==kind]:
        if cur and t+D[r]["tok"]>cap: B.append((kind,cur)); cur=[]; t=0
        cur.append(r); t+=D[r]["tok"]
    if cur: B.append((kind,cur))
ver={max(m):",".join(sorted(m)) for m in cl.values()}
for i,(kind,b) in enumerate(B):
    with open(f"{a.out}/manifests/batch{i}_{kind}.txt","w") as o: [o.write(f"{os.path.abspath(D[r]['path'])}\tversions:{ver[r]}\n") for r in b]
st=(f"documents {len(docs)} ({sum(d['tok'] for d in docs)} tok) -> {len(reps)} latest versions ({sum(D[r]['tok'] for r in reps)} tok)\n"
    f"batches {len(B)}: "+", ".join(f"batch{i}_{k} {len(b)} docs {sum(D[r]['tok'] for r in b)} tok" for i,(k,b) in enumerate(B))+"\n")
open(f"{a.out}/stats.txt","w").write(st); print(st)
