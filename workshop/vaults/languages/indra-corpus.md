---
name: "indra-corpus"
description: "Turn a large body of material (hundreds of thousands of tokens of notes, papers, chat exports, drafts) into a tested layered indra memory that fits in a chat. Use when the user uploads or points to long material and wants Claude to remember, carry or work across it, or says it is too big for context."
---

# indra-corpus

Proven on a 627k-token physics corpus (129 documents): full memory 88.6k real Claude tokens answered 40/42 and ~35/36 on two independent quizzes; the 16.4k-token always-loaded core answered ~24/36 and never invented an answer. Budget in real Claude tokens: public tokenizers undercount markdown by ~1.45x (count_tokens API is free). Steps below; each was needed.

## 1 Prepare (script, minutes)
Write the script at the end to `corpus.py`; run `python3 corpus.py OUT FILES... [--split REGEX]`.
It splits files into documents (default separator: "New file" markers; set `--split` for others, or pass one file per document), removes exact duplicates, clusters versions (>=60% overlap; the latest is kept, older ones listed), and writes reading batches of ~34k tokens. Tested: 627k -> 296k tokens with nothing lost (old versions stay in docs/).
Tell the user the counts before reading.

## 2 Detail layer L2 (parallel readers)
One reader per batch (subagents if available, else sequentially). Each reads every document in its manifest fully and writes one entry per document:
```
[dNNN] <title> (versions: <ids>)
kind: ... | status: current / superseded by / partly retracted
claims: one terse sutra line each; the document's own labels and verdicts; every number, symbol, equation verbatim
retracted/changed: `X was Y because Z` for every retraction or correction
open: problems it names
```
Size: ~10-20% of source for dense technical text, ~6-8% for prose. When trimming, drop adjectives and secondary numbers, never names or reasons (tested: the only losses were a convention's name and a reason, both cut while trimming). Scripts/code: 2-4 lines each: what it checks, key numbers, asserts that cannot fail.
Concatenate entries into `l2.md`; keep this copy fixed (readers sometimes rewrite their part later).

## 3 Core L0 + L1 (one reader)
From all of L2 plus the latest authoritative document, write `hot.md`:
- L0: one line, what it is now
- L1: legend; current state; status of each named claim with its deciding number and doc id; full retraction register; open items; which doc is authoritative where they conflict
- digest: one line per L2 entry with its single most-asked result, number verbatim. This is what makes the core useful: without it a 6.4k core scored 9/36 on held-out questions (corrected key); with it (16.4k) 19/36 strict, ~24/36 hand-checked
- index: topic -> doc ids
Budget: state it in tokens and measure. Current state must be in the core, not L2.

## 4 Prove it (independent quiz)
Quiz-makers who never see the memory each read 3-4 raw documents and write ~12 questions as JSON: `{"q","a","must":[[alternatives]...],"source","quote"}` (numbers, verdicts, retractions, why). Fresh readers answer from: core only; full memory (core + L2 + index). Grade with keyword groups, then hand-check every miss (graders miss correct paraphrases). Report: tokens and score per layer, and what was lost.

## 5 Question time (when files can be searched)
Do not attach memory.md for lookups: build a ~1-2.5k-token context per question from the raw docs + memory with the longrun skill's focus.py (section search, verbatim). Tested (corrected key): readers 33-35/36 from 0.9-2.4k-token contexts vs 33/36 for the 88.6k full memory (a tie, at ~6-8x lower cost even with caching). Keep the core for orientation and cross-document totals.

## 6 Deliver
`hot.md` (attach every session), `memory.md` = hot + L2 + index (attach for history and exact numbers), the docs/ folder, results. Ask before saving anything as the user's memory. Update later with the indra skill: edit in place, old value into `was`.

## Not for
Images of number-dense or equation-dense material: digits fail first (see sutra-glyph limits).

## corpus.py
```python
#!/usr/bin/env python3
"""corpus.py: prepare a large text corpus for an indra memory build.
Splits files into documents, removes exact duplicates, clusters versions (>=60% 5-word-shingle overlap; latest = representative),
and writes reading batches sized for parallel readers.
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
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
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
```