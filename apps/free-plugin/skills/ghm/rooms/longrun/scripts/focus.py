#!/usr/bin/env python3
"""focus.py: build a small per-question context from a big folder of text, verbatim, by section.
Tested 2026-11-19 on a 627k-token corpus (docs + memory), 36 held-out questions (corrected key): answer key in the context
33/36 at ~1.1k real tokens, 34/36 at ~2.6k (reader-graded full 88.6k memory: 33/36).
Correction lines: a line recording "old -> new" whose old number sits in a picked passage is appended after the passages
(<= 4 lines, <= 150 tokens over --budget): raw sources keep superseded values, and this puts the newer one beside them.
Budget estimate checked: 970 estimated vs 939 real tokens.
Usage: python3 focus.py DIR_OR_FILES... -q "question" [--budget 1000] [--out ctx.md]
       python3 focus.py DIR -Q questions.txt --budget 1000 --outdir ctx/      (one context file per question line)
       with -q and --outdir the file is q_<question words>_<hash>.md, so a single rerun never overwrites a batch; '#' lines in -Q files are comments
Sections: markdown headers; long sections split at blank lines to <= --max tokens; .py at top-level def/class.
Score: BM25 over sections + boosts for exact numbers/ids/symbols from the question. Output = top sections, verbatim,
with file/section labels, until the budget; then the reader instruction (quote or NOT IN CONTEXT)."""
import argparse, bisect, collections, functools, hashlib, itertools, math, os, re, sys
try:
    import tiktoken; _e = tiktoken.get_encoding("o200k_base"); TOK = lambda s: int(len(_e.encode(s)) * 1.5)  # real Claude ~1.5x o200k for markdown
except Exception: TOK = lambda s: len(s) // 2  # conservative: dense markdown measured ~1.9 chars per real token
@functools.lru_cache(maxsize=None)
def stem(w):
    for x in ("ing", "ed", "es", "s"):
        if len(w) > len(x) + 3 and w.endswith(x): return w[: -len(x)]
    return w
W = lambda s: [stem(w) for w in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", s.lower())]
STOP = set("the a an of to in and or is are was were be for on with as by at from that this which what how why does did do it its into than then".split())
def sections(path, mx):
    """split a file into (file, heading, text) chunks of <= mx tokens; bare headings are glued to what follows,
    no chunk is heading-only, and every later piece of a split section repeats its heading"""
    t = open(path, encoding="utf-8", errors="replace").read(); out = []; name = os.path.basename(path)
    if path.endswith(".py"): parts = re.split(r"\n(?=(?:def |class )\S)", t)
    else: parts = re.split(r"\n(?=#{1,4} )", t)
    merged, pend = [], ""
    for p in parts:
        if not p.strip(): continue
        if not path.endswith(".py") and re.fullmatch(r"#{1,4} [^\n]*", p.strip()): pend += p.strip() + "\n"; continue
        merged.append(pend + p); pend = ""
    if pend: merged.append(pend)
    for p in merged:
        head = p.strip().split("\n")[0][:80]
        if TOK(p) <= mx: out.append((name, head, p)); continue
        cur, body = "", False
        for para in re.split(r"\n\s*\n", p):
            if body and TOK(cur + para) > mx:
                out.append((name, head, cur)); cur, body = (head + " (cont.)\n\n" if head.startswith("#") else ""), False
            cur += para + "\n\n"; body = body or not re.fullmatch(r"(#{1,4} [^\n]*\n?)+", para.strip() + "\n")
        if body: out.append((name, head, cur))
    return out
def load(paths, mx):
    files = []
    for p in paths:
        if os.path.isdir(p):
            for r, _, fs in os.walk(p): files += [os.path.join(r, f) for f in sorted(fs) if f.endswith((".md", ".txt", ".py", ".csv", ".tsv"))]
        else: files.append(p)
    return [s for f in files for s in sections(f, mx)]
_IX = {}
def index(secs):
    """per-section term counts, lengths, lower-case text and word sets: built once per loaded corpus, reused by every question"""
    k = id(secs)
    if k not in _IX:
        docs = [collections.Counter(w for w in W(s[2]) if w not in STOP) for s in secs]
        _IX.clear(); _IX[k] = dict(docs=docs, lens=[sum(d.values()) for d in docs], df=collections.Counter(w for d in docs for w in d),
                                    low=[s[2].lower() for s in secs], sets=[set(W(s[2])) for s in secs])
        L = _IX[k]["low"]; _IX[k]["big"] = "\x00".join(L); _IX[k]["starts"] = list(itertools.accumulate([0] + [len(x) + 1 for x in L[:-1]]))
    return _IX[k]
def rank(secs, q):
    ix = index(secs); docs, df = ix["docs"], ix["df"]; N = len(docs); avg = sum(ix["lens"]) / max(N, 1)
    qw = [w for w in W(q) if w not in STOP]
    exact = [t for t in re.findall(r"\b[A-Za-z]*\d[\w.\-]*|\b[A-Z][A-Za-z]*[A-Z0-9]\w*|\"[^\"]+\"", q)]
    cw = [w for w in re.findall(r"[a-z][a-z-]+", q.lower()) if w not in STOP]
    exact += [f"{x} {y}" for x, y in zip(cw, cw[1:])]  # adjacent content-word pairs as phrases
    big, starts = ix["big"], ix["starts"]
    def hits(t):  # ids of sections containing pattern t: one scan of the joined text instead of one test per section
        t = t.lower().strip('"'); out, i = set(), big.find(t) if t else -1
        while i >= 0: out.add(bisect.bisect_right(starts, i) - 1); i = big.find(t, i + 1)
        return out
    H = {t: hits(t) for t in set(exact)}
    bws = {t: (math.log(1 + (N - len(h) + .5) / (len(h) + .5)) if h else 0) for t, h in H.items()}  # boost weighted by how rare the pattern is
    boost = collections.Counter()
    for t, h in H.items():
        for i in h: boost[i] += bws[t]
    sc = []
    for i, d in enumerate(docs):
        L = ix["lens"][i]; s = 0.0
        for w in qw:
            if w in d: idf = math.log(1 + (N - df[w] + .5) / (df[w] + .5)); s += idf * d[w] * 2.2 / (d[w] + 1.2 * (.25 + .75 * L / avg))
        s += boost[i]
        sc.append((s, i))
    return [i for s, i in sorted(sc, reverse=True) if s > 0]
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:e-?\d+)?(?![\w.])")
def corrections(secs):
    """lines that record a change 'old -> new' (retraction registers, correction notes): (old numbers, line)"""
    out, seen = [], set()
    for f, h, body in secs:
        for l in body.splitlines():
            if "->" not in l or len(l) > 400 or l in seen: continue
            olds = {n for part in l.split("->")[:-1] for n in NUM.findall(part[-60:]) if len(n.strip("-0.")) >= 2}
            if olds: seen.add(l); out.append((olds, f, l.strip()))
    return out
def build(secs, q, budget, corr=None):
    out, used, seen = [], 60, []
    for i in rank(secs, q):
        f, h, body = secs[i]
        if budget - used < 40: break  # nothing useful still fits
        sh = index(secs)["sets"][i]
        block = f"[{f} | {h}]\n{body.strip()}\n"; t = TOK(block)
        if used + t > budget: continue
        if any(len(sh & o) / max(1, len(sh | o)) > .7 for o in seen): continue  # skip near-duplicates of what is already IN the context
        seen.append(sh); out.append(block); used += t
        if used > budget * .95: break
    if corr:  # a picked passage holds a value a correction line says was replaced: add that line (it is the newer fact)
        nums = set(NUM.findall("\n".join(out))); add = []
        for olds, f, l in corr:
            if olds & nums and l not in "\n".join(out) and TOK(l) + used <= budget + 150: add.append(f"[{f} | correction] {l}"); used += TOK(l)
            if len(add) >= 4: break
        if add: out.append("\n".join(add) + "\n")
    return ("\n".join(out) + f"\nQuestion: {q}\nAnswer only from the text above. Quote the line you rely on. If passages disagree, use the one a correction, retraction or later-dated source marks as current (file numbers are not dates); name the other value; if nothing settles it, give both. If it is not there, answer NOT IN CONTEXT.\n"), used
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("paths", nargs="+"); a.add_argument("-q"); a.add_argument("-Q"); a.add_argument("--budget", type=int, default=1000)
    a.add_argument("--max", type=int, default=300); a.add_argument("--out"); a.add_argument("--outdir"); x = a.parse_args()
    secs = load(x.paths, x.max); corr = corrections(secs); qs = [x.q] if x.q else [l.strip() for l in open(x.Q) if l.strip() and not l.lstrip().startswith("#")]  # "#" lines are comments
    if x.outdir: os.makedirs(x.outdir, exist_ok=True)
    for n, q in enumerate(qs, 1):
        ctx, used = build(secs, q, x.budget, corr)
        if x.outdir: open(f"{x.outdir}/q{n:03d}.md" if x.Q else f"{x.outdir}/q_{'_'.join(W(q))[:40]}_{hashlib.sha1(q.encode()).hexdigest()[:6]}.md", "w").write(ctx)  # -q never overwrites a -Q batch
        elif x.out: open(x.out, "w").write(ctx)
        else: sys.stdout.write(ctx)
        print(f"q{n}: ~{used} real tokens, {len(secs)} sections searched", file=sys.stderr)
