"""negative-space: organize GHM's pieces by what is missing between them.

    python workshop/research/2026-12-19_novel-arrangements/negative-space/negative_space.py [repo]

Pieces are the installer folders (a folder holding install.py) under loadout/guards, loadout/checks, loadout/kits.
Three signals weight an edge between two pieces:
  stack   pieces named together in a stack (loadout/stacks/*.txt, `stack X` lines expanded)
  change  pieces whose files changed in the same commit (last COMMITS commits, commits wider than WIDE skipped;
          installed copies under .claude/ map back to the one piece that owns a file of that name)
  words   tf-idf cosine of the pieces' words (README.md / SKILL.md, else the docstrings of the piece's .py files)
Outputs, beside this script: negative-space.md (report) and negative-space.html (picture, holes dashed).
Read-only over the repo; standard library only.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

T0 = time.time()
HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[3]
LO = REPO / "loadout"
COMMITS, WIDE = 2500, 25
STRONG = 0.30          # an edge this heavy counts as "strong" for triads
ABSENT = 0.05          # A-C at or below this counts as "absent"
STOP = set("""a an the and or of to in on for is are be it its this that with as by at from not no do does
when what which who than then into out one two any all each every so if but only also there their they them
we you your our was were has have had can will may must more less same other some such just own over up down
use used uses file files line lines run runs python py md install installs installed piece pieces hook hooks
session sessions ghm githubmaster see here how off once new before after else where why stdin stdout json
args argv true false none self return main def import path repo text set get selftest base says said""".split())


def tok(s: str) -> list[str]:
    return [w for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in STOP]


# ---------- pieces ----------
pieces: dict[str, Path] = {}
for top in ("guards", "checks", "kits"):
    for inst in sorted((LO / top).rglob("install.py")):
        d = inst.parent
        pieces[d.relative_to(LO).as_posix()] = d
P = sorted(pieces)
N = len(P)


def short(p: str) -> str:
    return p.split("/")[-1]


def kit_of(p: str) -> str:
    return p.rsplit("/", 1)[0]


# ---------- signal 1: stacks ----------
raw_stacks: dict[str, list[str]] = {}
for f in sorted((LO / "stacks").glob("*.txt")):
    raw_stacks[f.stem] = [ln.strip() for ln in f.read_text(encoding="utf-8", errors="replace").splitlines()
                          if ln.strip() and not ln.lstrip().startswith("#")]


def expand(name: str, seen: set | None = None) -> set[str]:
    seen = set() if seen is None else seen
    if name in seen or name not in raw_stacks:
        return set()
    seen.add(name)
    out = set()
    for ln in raw_stacks[name]:
        if ln.startswith("stack "):
            out |= expand(ln.split()[1], seen)
        else:
            p = ln.split()[0].rstrip("/")
            p = p if p in pieces else p.split("+")[0]        # `x.base+dash` is its own folder; else fall back
            if p in pieces:
                out.add(p)
    return out


stacks = {s: expand(s) for s in raw_stacks}
stacks = {s: m for s, m in stacks.items() if m}
in_stack = set().union(*stacks.values()) if stacks else set()
stack_co = Counter()
for m in stacks.values():
    for a, b in combinations(sorted(m), 2):
        stack_co[(a, b)] += 1

# ---------- signal 2: co-change ----------
owner_of_name: dict[str, set[str]] = defaultdict(set)
for p, d in pieces.items():
    for f in d.iterdir():
        if f.is_file() and f.name not in ("install.py", "README.md", "SKILL.md") and f.suffix in (".py", ".sh", ".js", ".md"):
            owner_of_name[f.name].add(p)


def owner(path: str) -> str | None:
    if path.startswith("loadout/"):
        parts = path[len("loadout/"):].split("/")
        for k in range(len(parts) - 1, 0, -1):
            cand = "/".join(parts[:k])
            if cand in pieces:
                return cand
        return None
    if path.startswith(".claude/"):
        own = owner_of_name.get(path.rsplit("/", 1)[-1])
        if own and len(own) == 1:
            return next(iter(own))
    return None


log = subprocess.run(["git", "-C", str(REPO), "log", f"-n{COMMITS}", "--no-merges", "--name-only",
                      "--format=@@%H"], capture_output=True, text=True, errors="replace").stdout
change_co, change_n, n_commits, n_wide = Counter(), Counter(), 0, 0
for block in log.split("@@")[1:]:
    files = [x for x in block.splitlines()[1:] if x.strip()]
    n_commits += 1
    if len(files) > WIDE:
        n_wide += 1
        continue
    own = sorted({o for o in map(owner, files) if o})
    for o in own:
        change_n[o] += 1
    for a, b in combinations(own, 2):
        change_co[(a, b)] += 1

# ---------- signal 3: words ----------
DOC = re.compile(r'^\s*(?:#.*\n|\s)*(?:r?"""|\'\'\')(.*?)(?:"""|\'\'\')', re.S)
words: dict[str, Counter] = {}
src_kind = Counter()
for p, d in pieces.items():
    txt = ""
    for nm in ("README.md", "SKILL.md"):
        if (d / nm).is_file():
            txt += (d / nm).read_text(encoding="utf-8", errors="replace")[:6000]
    if txt:
        src_kind["readme"] += 1
    else:
        for f in sorted(d.glob("*.py")):
            if f.name == "install.py":
                continue
            m = DOC.match(f.read_text(encoding="utf-8", errors="replace")[:8000])
            if m:
                txt += m.group(1) + "\n"
        src_kind["docstring" if txt else "none"] += 1
    words[p] = Counter(tok(txt))
df = Counter()
for c in words.values():
    df.update(set(c))
vec = {}
for p, c in words.items():
    v = {w: (1 + math.log(n)) * math.log(N / df[w]) for w, n in c.items() if 1 < df[w] < N * 0.3}
    norm = math.sqrt(sum(x * x for x in v.values())) or 1
    vec[p] = {w: x / norm for w, x in v.items()}


def cos(a: str, b: str) -> float:
    va, vb = vec[a], vec[b]
    if len(va) > len(vb):
        va, vb = vb, va
    return sum(x * vb.get(w, 0) for w, x in va.items())


# ---------- combine ----------
max_s = max(stack_co.values(), default=1)
edges: dict[tuple, dict] = defaultdict(lambda: {"stack": 0.0, "change": 0.0, "words": 0.0})
for (a, b), n in stack_co.items():
    edges[(a, b)]["stack"] = n / max_s
for (a, b), n in change_co.items():
    if n < 2:
        continue                                        # one shared commit is chance, not coupling
    j = n / (change_n[a] + change_n[b] - n)             # Jaccard of the two pieces' commits
    edges[(a, b)]["change"] = min(1.0, 2 * j)
for a, b in combinations(P, 2):
    c = cos(a, b)
    if c >= 0.10:
        edges[(a, b)]["words"] = min(1.0, 1.5 * c)


def weight(e: dict) -> float:
    vals = sorted(e.values(), reverse=True)
    return vals[0] * 0.6 + vals[1] * 0.25 + vals[2] * 0.15   # strongest signal leads, agreement adds


W = {k: weight(e) for k, e in edges.items()}


def w(a: str, b: str) -> float:
    return W.get((a, b) if a < b else (b, a), 0.0)


adj: dict[str, dict] = defaultdict(dict)
for (a, b), x in W.items():
    if x >= STRONG:
        adj[a][b] = x
        adj[b][a] = x

# ---------- (1) structural holes ----------
best: dict[tuple, tuple] = {}
brokers: dict[tuple, set] = defaultdict(set)
for bn, nb in adj.items():
    for a, c in combinations(sorted(nb), 2):
        if w(a, c) > ABSENT or len({kit_of(a), kit_of(bn), kit_of(c)}) < 3:   # variants of one kit are not a hole
            continue
        s = math.sqrt(nb[a] * nb[c])
        brokers[(a, c)].add(bn)
        if (a, c) not in best or s > best[(a, c)][0]:
            best[(a, c)] = (s, a, bn, c)


def score(t: tuple) -> float:
    return t[0] * (1 + 0.25 * (len(brokers[(t[1], t[3])]) - 1))


ranked = sorted(best.values(), key=lambda t: -score(t))
# spread the top 10: at most 2 holes per broker so one hub does not fill the list
top10, per_b = [], Counter()
for t in ranked:
    if per_b[t[2]] < 2:
        top10.append(t)
        per_b[t[2]] += 1
    if len(top10) == 10:
        break


def closing_piece(a: str, bn: str, c: str) -> tuple[str, str]:
    """Name and describe the missing piece from A's and C's own words, with the broker's shared words as glue."""
    va, vc, vb = vec[a], vec[c], vec[bn]
    ta = [x for x in sorted(va, key=lambda x: -va[x]) if x not in vc][:3] or [short(a).split(".")[0]]
    tc = [x for x in sorted(vc, key=lambda x: -vc[x]) if x not in va][:3] or [short(c).split(".")[0]]
    glue = [x for x in sorted(vb, key=lambda x: -vb[x]) if x in va or x in vc][:3]
    top = a.split("/")[0] if a.split("/")[0] == c.split("/")[0] else bn.split("/")[0]
    kitname = ta[0]
    name = f"{top}/{kitname}/{kitname}.{tc[0]}"
    does = (f"{top[:-1]} that takes what `{short(a)}` holds ({', '.join(ta)}) to where `{short(c)}` acts "
            f"({', '.join(tc)}); today only `{short(bn)}` links them" + (f" (via {', '.join(glue)})" if glue else ""))
    return name, does


fills = [(a, bn, c, *closing_piece(a, bn, c)) for _, a, bn, c in top10]


def lead(a: str, b: str) -> str:
    e = edges[(a, b) if a < b else (b, a)]
    return max(e, key=e.get)


legs = Counter("+".join(sorted((lead(a, bn), lead(bn, c)))) for _, a, bn, c in best.values())
mixed = sum(n for k, n in legs.items() if k.split("+")[0] != k.split("+")[1])

# ---------- (2) concept lattice: stacks x pieces ----------
S = sorted(stacks)
objs = {s: frozenset(stacks[s]) for s in S}
concepts: dict[frozenset, frozenset] = {}
frontier = [objs[s] for s in S]                     # intents are closed under intersection: grow from the stacks
while frontier:
    nxt = []
    for i in frontier:
        if not i or i in concepts:
            continue
        concepts[i] = frozenset(s for s in S if i <= objs[s])
        nxt += [i & objs[s] for s in S if (i & objs[s]) not in concepts]
    frontier = nxt
unnamed = []
for intent, extent in concepts.items():
    if len(extent) < 2 or len(intent) < 2 or any(objs[s] == intent for s in S):
        continue
    unnamed.append((len(extent) * len(intent), intent, extent))
unnamed.sort(key=lambda t: (-t[0], -len(t[2])))
lattice_edges = sum(1 for i1 in concepts for i2 in concepts if i1 < i2 and
                    not any(i1 < i3 < i2 for i3 in concepts))


def sig(a: str, b: str) -> str:
    e = edges.get((a, b) if a < b else (b, a), {})
    return "/".join(f"{e.get(k, 0):.1f}" for k in ("stack", "change", "words"))


def label(intent: frozenset) -> str:
    ws = Counter()
    for p in intent:
        ws.update(vec[p])
    return "-".join(k for k, _ in ws.most_common(2)) or "group"


# ---------- (3) islands ----------
touched = {o for k in change_co for o in k}
islands = [p for p in P if p not in in_stack and p not in touched]
isl_by_top = Counter(p.split("/")[0] for p in islands)
isl_by_kit = Counter(kit_of(p) for p in islands)
never_changed = [p for p in islands if change_n[p] == 0]

# ---------- report ----------
el = time.time() - T0
nstrong = sum(1 for x in W.values() if x >= STRONG)
hub = Counter(t[2] for t in best.values())
out: list[str] = []
pr = out.append
pr("# negative-space: GHM organized by what is missing\n")
pr(f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `negative_space.py` in {el:.1f}s. Picture: `negative-space.html`.\n")
pr("## Inputs")
pr(f"- pieces (installer folders under guards, checks, kits): **{N}**")
pr(f"- stacks with at least one piece: **{len(stacks)}**; pieces in some stack: **{len(in_stack)}**")
pr(f"- commits read: **{n_commits}** ({n_wide} touching more than {WIDE} files skipped); "
   f"pieces changed in a kept commit: **{len(change_n)}**; co-changed pairs: **{len(change_co)}** "
   f"({sum(1 for n in change_co.values() if n >= 2)} with 2+ shared commits)")
pr(f"- piece words from README/SKILL: {src_kind['readme']}, from docstrings: {src_kind['docstring']}, none: {src_kind['none']}")
pr(f"- weighted edges: **{len(W)}**; strong (>= {STRONG}): **{nstrong}**; edges carrying stack "
   f"{sum(1 for e in edges.values() if e['stack'])}, change {sum(1 for e in edges.values() if e['change'])}, "
   f"words {sum(1 for e in edges.values() if e['words'])}\n")
pr(f"## 1. Structural holes: {len(best)} open triads\n")
pr(f"A-B and B-C strong (>= {STRONG}), A-C at most {ABSENT}, A and C not variants of one kit. Ranked by the geometric "
   "mean of the two strong edges, +25% per extra broker; at most 2 per broker in the top 10.\n")
pr("Signals are stack/change/words for A-B then B-C, each 0..1.\n")
pr("| # | A | broker B | C | strength | signals | brokers | the piece that would close it |")
pr("|---|---|---|---|---|---|---|---|")
for i, ((s, *_), (a, bn, c, nm, does)) in enumerate(zip(top10, fills), 1):
    pr(f"| {i} | `{a}` | `{bn}` | `{c}` | {s:.2f} | {sig(a, bn)}; {sig(bn, c)} | {len(brokers[(a, c)])} | **`{nm}`**: {does} |")
pr(f"\nHoles whose two strong edges are led by different signals (e.g. A-B by stack, B-C by co-change): "
   f"**{mixed}** of {len(best)}. Holes with both legs from stacks: {legs['stack+stack']}; both from co-change: "
   f"{legs['change+change']}; both from words: {legs['words+words']}.")
pr("\nBrokers on the most holes (the only link between many pairs):\n")
for bn, n in hub.most_common(8):
    pr(f"- `{bn}`: {n} holes, {len(adj[bn])} strong neighbours")
pr(f"\n## 2. Unnamed stacks: {len(unnamed)} groupings no stack names\n")
pr(f"Concept lattice of {len(S)} stacks x {len(in_stack)} pieces: **{len(concepts)}** concepts, {lattice_edges} cover "
   "edges. A concept is a set of pieces plus every stack holding all of them. Listed: 2+ pieces shared by 2+ stacks, "
   "not exactly equal to any stack; ranked by stacks x pieces.\n")
for i, (sc, intent, extent) in enumerate(unnamed[:12], 1):
    pr(f"{i}. **`{label(intent)}`**: {len(intent)} pieces, in {len(extent)} stacks ({', '.join(sorted(extent))})  ")
    pr("   " + ", ".join(f"`{short(p)}`" for p in sorted(intent)))
pr(f"\n## 3. Islands: {len(islands)} of {N} pieces in no stack and no co-change\n")
pr("By group: " + ", ".join(f"{k} {v}" for k, v in isl_by_top.most_common()) +
   f". Of them {len(never_changed)} changed in no kept commit at all.\n")
pr("Kits with the most islands: " + ", ".join(f"`{k}` {v}" for k, v in isl_by_kit.most_common(8)) + "\n")
for p in islands:
    pr(f"- `{p}`")
(HERE / "negative-space.md").write_text("\n".join(out) + "\n", encoding="utf-8")

# ---------- picture ----------
show: set[str] = set()
for a, bn, c, *_ in fills:
    show |= {a, bn, c}
for (a, b), x in sorted(W.items(), key=lambda kv: -kv[1])[:140]:
    show |= {a, b}
nodes = sorted(show)
links = [{"s": a, "t": b, "w": round(x, 3), "k": max(edges[(a, b)], key=edges[(a, b)].get)}
         for (a, b), x in W.items() if a in show and b in show and x >= STRONG]
data = json.dumps({"nodes": [{"id": p, "g": p.split("/")[0]} for p in nodes], "links": links,
                   "holes": [{"s": a, "t": c, "b": bn, "n": nm} for a, bn, c, nm, _ in fills],
                   "islands": islands})
HTML = """<!doctype html><meta charset=utf-8><title>negative-space</title>
<style>body{margin:0;font:12px sans-serif;background:#111;color:#ddd}#k{position:fixed;top:8px;left:8px;background:#000c;padding:8px;max-width:300px}
svg{width:100vw;height:100vh}</style><div id=k><b>negative-space</b>: GHM by what is missing<br>
nodes: <span style=color:#6cf>guards</span> <span style=color:#fc6>checks</span> <span style=color:#9e7>kits</span><br>
edges: <span style=color:#58f>stack</span>, <span style=color:#f93>co-change</span>, <span style=color:#999>words</span> (strongest signal)<br>
<span style=color:#f46>dashed red = hole; label = the piece that would close it</span><br>
<span id=isl></span></div><svg id=s></svg><script>
const D=__DATA__;const W=innerWidth,H=innerHeight,C={guards:'#6cf',checks:'#fc6',kits:'#9e7'},
E={stack:'#58f',change:'#f93',words:'#999'};const ns=D.nodes,by={};
ns.forEach((n,i)=>{by[n.id]=n;const a=i*2.399;n.x=W/2+Math.cos(a)*Math.sqrt(i)*22;n.y=H/2+Math.sin(a)*Math.sqrt(i)*22;n.vx=n.vy=0});
const L=D.links.map(l=>({s:by[l.s],t:by[l.t],w:l.w,k:l.k})),Hs=D.holes.map(h=>({s:by[h.s],t:by[h.t],n:h.n}));
for(let it=0;it<500;it++){for(let i=0;i<ns.length;i++)for(let j=i+1;j<ns.length;j++){const a=ns[i],b=ns[j];
let dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy+.01;if(d2>90000)continue;const f=700/d2;a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f}
L.forEach(l=>{const dx=l.t.x-l.s.x,dy=l.t.y-l.s.y;const f=.006*l.w;l.s.vx+=dx*f;l.s.vy+=dy*f;l.t.vx-=dx*f;l.t.vy-=dy*f});
ns.forEach(n=>{n.vx+=(W/2-n.x)*.004;n.vy+=(H/2-n.y)*.004;n.x+=n.vx*.5;n.y+=n.vy*.5;n.vx*=.6;n.vy*=.6})}
let s='';L.forEach(l=>s+=`<line x1=${l.s.x} y1=${l.s.y} x2=${l.t.x} y2=${l.t.y} stroke=${E[l.k]} stroke-opacity=.45 stroke-width=${.5+3*l.w}/>`);
Hs.forEach(h=>{s+=`<line x1=${h.s.x} y1=${h.s.y} x2=${h.t.x} y2=${h.t.y} stroke=#f46 stroke-width=2.5 stroke-dasharray=7,5><title>${h.n}</title></line>`;
s+=`<text x=${(h.s.x+h.t.x)/2} y=${(h.s.y+h.t.y)/2-3} fill=#f46 font-size=11>${h.n.split('/').pop()}?</text>`});
ns.forEach(n=>{const c=C[n.g];s+=`<circle cx=${n.x} cy=${n.y} r=5 fill=${c}><title>${n.id}</title></circle>`;
s+=`<text x=${n.x+6} y=${n.y+3} fill=#bbb font-size=9>${n.id.split('/').pop()}</text>`});
const I=D.islands,cols=Math.ceil(I.length/Math.max(1,Math.floor((H-20)/11)));
I.forEach((p,i)=>{const per=Math.ceil(I.length/cols),x=W-150*cols+150*Math.floor(i/per),y=20+11*(i%per);
s+=`<circle cx=${x} cy=${y-3} r=3 fill=none stroke=${C[p.split('/')[0]]}><title>${p}</title></circle><text x=${x+6} y=${y} fill=#777 font-size=9>${p.split('/').pop()}</text>`});
document.getElementById('isl').textContent=`hollow column at right: ${I.length} islands (no stack, no co-change)`;
document.getElementById('s').innerHTML=s;</script>"""
(HERE / "negative-space.html").write_text(HTML.replace("__DATA__", data), encoding="utf-8")

print(f"pieces {N} | stacks {len(stacks)} (pieces in a stack {len(in_stack)}) | commits {n_commits} (wide {n_wide})")
print(f"words: readme {src_kind['readme']} docstring {src_kind['docstring']} none {src_kind['none']}")
print(f"edges {len(W)} strong {nstrong} | holes {len(best)} | concepts {len(concepts)} unnamed {len(unnamed)} | "
      f"islands {len(islands)} ({dict(isl_by_top)})")
for i, (a, bn, c, nm, _) in enumerate(fills, 1):
    print(f"hole {i}: {short(a)} -[{short(bn)}]- {short(c)}  [{sig(a, bn)}; {sig(bn, c)}]  => {nm}")
print(f"hole legs: {dict(legs)} mixed {mixed}")
for bn, n in hub.most_common(3):
    print(f"broker {short(bn)}: {n} holes")
for sc, intent, extent in unnamed[:5]:
    print(f"unnamed {label(intent)}: {len(intent)} pieces x {len(extent)} stacks")
print(f"done in {time.time() - T0:.1f}s")
