"""The brain's connectome: which note points at which, and (when coactivation.py has run) which notes fire together. Reads only.

A real brain is mostly wiring, and it is mapped two ways. The structural map is the axons: here, every `path` or
[link](path) in a note that names another brain file is one synapse. The functional map is co-activation: regions that
light up in the same task, here notes the same session opened or edited (`coactivation.py` writes it to _sleep/). Where
the two disagree is the interesting part, as in a head: the most decoupled regions are the higher ones, not the sensory
ones (Preti and Van De Ville 2019). Prints: HUBS (most pointed at), PROJECTS (repo files the brain reaches for), ISLANDS
(nothing points at them and the map does not name them), SEVERED (a path with no file behind it), and with the
functional map: FIRE TOGETHER NOT WIRED, WIRED NEVER FIRED, and each note's decoupling. Nothing here is a verdict.
Usage: python -I -B brain/connectome.py [--tsv OUT.tsv] [--html OUT.html] [--degrees OUT.tsv] [--top N] [--selftest]
"""
import argparse
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent              # a path that lives outside brain/ but inside the repo is a projection, not a severed tract
SKIP = {"_archive", "_sleep", "_me/archive", "_me/mods", "Planvibes", "library/texts", "node_modules", "__pycache__"}
MAP = "CLAUDE.md"
GITMODULES = re.compile(r"^\s*path\s*=\s*(\S+)", re.M)


def submodules():
    """Submodule folders of the repo that are empty in this checkout: a path under one cannot be checked here."""
    f = REPO / ".gitmodules"
    names = GITMODULES.findall(f.read_text(encoding="utf8", errors="replace")) if f.is_file() else []
    return {n for n in names if not (REPO / n).is_dir() or not any((REPO / n).iterdir())}
TICK = re.compile(r"`([^`\n]{3,200})`")
LINK = re.compile(r"\]\(([^)\s]+)\)")
EXT = (".md", ".txt", ".py", ".ps1", ".json", ".tsv", ".jsonl")
# edge prefixes: '' a synapse to a brain file, '~' diffuse (a pattern such as <name>-CLAUDE.md, one edge per match),
# '>' a projection out into the repo, '!' severed (a path-shaped name with no file behind it)
OK = ("", "~")


def notes(root):
    for p in sorted(root.rglob("*")):
        if p.suffix in (".md", ".txt") and p.is_file():
            rel = p.relative_to(root).as_posix()
            if not any(rel == s or rel.startswith(s + "/") for s in SKIP):
                yield p, rel


def targets(root, src_rel, text):
    out = set()
    for c in TICK.findall(text) + LINK.findall(text):
        c = c.strip().split(" ")[0].split(":")[0].replace("\\", "/")
        if not c or not c.endswith(EXT) or c.startswith(("http", "~", "C/", "/", "$")) or "{" in c or c in (src_rel, Path(src_rel).name):
            continue                                     # $PSScriptRoot/x.ps1 is a shell variable, not a path
        c = c[6:] if c.startswith("brain/") else c
        pat = re.sub(r"<[^>]*>", "*", c)
        if "*" in pat:
            if not pat.startswith("../"):
                for m in root.glob(pat):
                    if m.is_file():
                        out.add("~" + m.relative_to(root).as_posix())
            continue
        tries = [c, (Path(src_rel).parent / c).as_posix()]
        hit = next((t for t in tries if not t.startswith("../") and (root / t).is_file()), None)
        if hit:
            out.add(hit)
        elif c.startswith("../") and (root / c).is_file():
            out.add(">" + c[3:])
        elif (REPO / c).is_file() or c.split("/")[0] in EMPTY_SUBMODULES:
            out.add(">" + c)                             # a submodule not checked out here cannot be called severed
        elif "/" in c or c.startswith("_"):
            out.add("!" + c)
    return out


EMPTY_SUBMODULES = set()


def build(root):
    global EMPTY_SUBMODULES
    EMPTY_SUBMODULES = submodules()
    edges = defaultdict(set)
    for p, rel in notes(root):
        edges[rel] = targets(root, rel, p.read_text(encoding="utf8", errors="replace"))
    return edges


def functional(root):
    """The functional map coactivation.py wrote, or (None, None) when it has not run."""
    a, c = root / "_sleep" / "activation.tsv", root / "_sleep" / "coactivation.tsv"
    if not (a.is_file() and c.is_file()):
        return None, None
    rows = lambda p: [l.split("\t") for l in p.read_text(encoding="utf8", errors="replace").splitlines() if l and not l.startswith("#")]
    act = {r[0]: int(r[1]) for r in rows(a) if len(r) >= 2}
    pair = {(r[0], r[1]): int(r[2]) for r in rows(c) if len(r) >= 3}
    return act, pair


def _kind(t):
    return t[0] if t[:1] in ("~", ">", "!") else ""


def _bare(t):
    return t[1:] if _kind(t) else t


def structural_pairs(edges):
    return {tuple(sorted((s, _bare(t)))) for s, ts in edges.items() for t in ts if _kind(t) in OK and s != _bare(t)}


def decoupling(edges, pair):
    """1 - Jaccard(structural neighbours, functional neighbours) per note with at least two of each."""
    s_n, f_n = defaultdict(set), defaultdict(set)
    for a, b in structural_pairs(edges):
        s_n[a].add(b); s_n[b].add(a)
    for (a, b), n in pair.items():
        if n >= 2:
            f_n[a].add(b); f_n[b].add(a)
    out = {}
    for rel in set(s_n) & set(f_n):
        if len(s_n[rel]) >= 2 and len(f_n[rel]) >= 2:
            out[rel] = round(1 - len(s_n[rel] & f_n[rel]) / len(s_n[rel] | f_n[rel]), 2)
    return out


def report(root, edges, top=8, act=None, pair=None):
    afferent = Counter(_bare(t) for ts in edges.values() for t in ts if _kind(t) in OK)
    projections = Counter(_bare(t) for ts in edges.values() for t in ts if _kind(t) == ">")
    severed = [(s, _bare(t)) for s, ts in edges.items() for t in ts if _kind(t) == "!"]
    mapped = {_bare(t) for t in edges.get(MAP, set())}
    islands = sorted(rel for rel in edges if afferent[rel] == 0 and rel != MAP and rel not in mapped and not rel.endswith("INDEX.md"))
    recip = sorted({tuple(sorted((a, b))) for a, ts in edges.items() for b in map(_bare, ts) if a != b and b in edges and a in map(_bare, edges[b])})
    n_edges = sum(len(ts) for ts in edges.values())
    lines = [f"CONNECTOME {len(edges)} notes, {n_edges} synapses, {len(afferent)} notes pointed at, {len(islands)} islands, "
             f"{sum(projections.values())} projections into the repo, {len(severed)} severed"]
    lines.append("HUBS       (most pointed at: the thalamus and hippocampus of this folder)")
    for t, n in afferent.most_common(top):
        lines.append(f"  {n:3}  {t}")
    if projections:
        lines.append("PROJECTS   (repo files the brain points at most: its motor cortex, where it reaches out)")
        for t, n in projections.most_common(top):
            lines.append(f"  {n:3}  ../{t}")
    if recip:
        lines.append(f"RECIPROCAL {len(recip)} pair(s) point at each other (a loop a reader can fall into)")
        for a, b in recip[:top]:
            lines.append(f"  {a}  <->  {b}")
    if islands:
        lines.append(f"ISLANDS    {len(islands)} note(s) nothing points at, and the map does not name (reachable only by search)")
        lines += [f"  {rel}" for rel in islands[:top * 3]]
        if len(islands) > top * 3:
            lines.append(f"  ... {len(islands) - top * 3} more (use --tsv)")
    if severed:
        lines.append(f"SEVERED    {len(severed)} synapse(s) point at a brain file that is not there")
        lines += [f"  {s}  ->  {t}" for s, t in sorted(severed)[:top * 3]]
        if len(severed) > top * 3:
            lines.append(f"  ... {len(severed) - top * 3} more (use --tsv)")
    if act is None:
        lines.append("FUNCTION   no functional map yet: run coactivation.py --write on the PC, then this again")
        return "\n".join(lines)
    wired = structural_pairs(edges)
    exists = lambda r: (root / r).is_file()
    unwired = [((a, b), n) for (a, b), n in sorted(pair.items(), key=lambda x: (-x[1], x[0]))
               if n >= 2 and (a, b) not in wired and exists(a) and exists(b)]
    silent = sorted((a, b) for a, b in wired if a in act and b in act and pair.get((a, b), 0) == 0)
    lines.append(f"FUNCTION   {len(act)} notes fired by sessions, {sum(1 for n in pair.values() if n >= 2)} pairs fired together twice or more")
    if unwired:
        lines.append(f"UNWIRED    {len(unwired)} pair(s) fire together (2+ sessions) with no synapse either way: a link the map could grow")
        lines += [f"  {n:3}  {a}  +  {b}" for (a, b), n in unwired[:top]]
    if silent:
        lines.append(f"SILENT     {len(silent)} synapse(s) join two notes that sessions open, but never in the same sitting")
        lines += [f"  {a}  ->  {b}" for a, b in silent[:top]]
    dec = decoupling(edges, pair)
    if dec:
        order = sorted(dec.items(), key=lambda x: (-x[1], x[0]))
        lines.append("DECOUPLED  (structure and function disagree most: in a head, the higher regions)")
        lines += [f"  {v:.2f}  {rel}" for rel, v in order[:top // 2 or 1]]
        lines.append("COUPLED    (structure and function agree most: the sensory regions)")
        lines += [f"  {v:.2f}  {rel}" for rel, v in order[::-1][:top // 2 or 1]]
    return "\n".join(lines)


def degrees(edges):
    """One row per note: in-degree (brain notes that point at it), out-degree (brain files it points at). Most pointed-at first."""
    inn = Counter(_bare(t) for ts in edges.values() for t in ts if _kind(t) in OK)
    out = {s: sum(1 for t in ts if _kind(t) in OK) for s, ts in edges.items()}
    names = sorted(set(inn) | set(out), key=lambda n: (-inn[n], -out.get(n, 0), n))
    return "note\tin\tout\n" + "".join(f"{n}\t{inn[n]}\t{out.get(n, 0)}\n" for n in names)


def tsv(edges):
    names = {"": "ok", "~": "diffuse", ">": "projection", "!": "severed"}
    rows = ["source\ttarget\tstate"]
    for s, ts in sorted(edges.items()):
        rows += [f"{s}\t{_bare(t)}\t{names[_kind(t)]}" for t in sorted(ts)]
    return "\n".join(rows) + "\n"


def html(edges, act=None, pair=None):
    """One self-contained page: structural synapses grey, functional (2+ sessions) orange. No network needed."""
    afferent = Counter(_bare(t) for ts in edges.values() for t in ts if _kind(t) in OK)
    links = [(s, _bare(t), "s") for s, ts in edges.items() for t in ts if _kind(t) in OK and s != _bare(t)]
    if pair:
        links += [(a, b, "f") for (a, b), n in pair.items() if n >= 2]
    names = sorted({x for l in links for x in l[:2]})
    idx = {n: i for i, n in enumerate(names)}
    nodes = [{"id": n, "folder": n.split("/")[0] if "/" in n else ".", "in": afferent.get(n, 0), "fired": (act or {}).get(n, 0)} for n in names]
    data = {"nodes": nodes, "links": [{"s": idx[a], "t": idx[b], "k": k} for a, b, k in links]}
    return (TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")))
            .replace("__N__", str(len(nodes))).replace("__E__", str(len(links))))


TEMPLATE = """<!doctype html><html><head><meta charset="utf-8"><title>Brain connectome</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:#fbfaf7;--fg:#222;--mute:#777;--s:#9a9a9a;--f:#e0801a;--panel:#fff;--line:#ddd}
@media (prefers-color-scheme:dark){:root{--bg:#141516;--fg:#e8e6e1;--mute:#999;--s:#555;--f:#f0a040;--panel:#1d1f21;--line:#333}}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.4 system-ui,sans-serif}
#top{padding:10px 16px;border-bottom:1px solid var(--line);display:flex;gap:16px;flex-wrap:wrap;align-items:center}
#top b{font-weight:600}.sw{display:inline-block;width:18px;height:3px;vertical-align:middle;margin-right:4px}
#wrap{display:flex;min-height:calc(100vh - 48px)}#map{flex:1;min-width:0}#side{width:300px;max-width:40vw;padding:12px 16px;border-left:1px solid var(--line);background:var(--panel);overflow:auto;font-size:13px}
#side h3{margin:0 0 6px;font-size:14px;word-break:break-all}#side ul{padding-left:18px;margin:4px 0 10px}#side li{word-break:break-all}
svg text{font-size:9px;fill:var(--fg);pointer-events:none}circle{cursor:pointer;stroke:var(--bg);stroke-width:1}
@media (max-width:700px){#wrap{flex-direction:column}#side{width:auto;max-width:none;border-left:0;border-top:1px solid var(--line)}}
</style></head><body>
<div id="top"><b>Brain connectome</b><span>__N__ notes, __E__ links</span>
<span><i class="sw" style="background:var(--s)"></i>points at (structural)</span>
<span><i class="sw" style="background:var(--f)"></i>fired together in 2+ sessions (functional)</span>
<span style="color:var(--mute)">size = how many notes point at it. Click a note. Drag to move.</span></div>
<div id="wrap"><svg id="map"></svg><div id="side"><h3>Click a note</h3><p style="color:var(--mute)">Grey links are paths written in the note. Orange links are sessions that opened both notes in one sitting. A note with many orange links and few grey ones is decoupled: the map has not caught up with how it is used.</p></div></div>
<script>
const D=__DATA__,svg=document.getElementById('map'),side=document.getElementById('side');
const hue={};let h=0;for(const n of D.nodes){if(!(n.folder in hue)){hue[n.folder]=(h*67)%360;h++}}
let W=svg.clientWidth||900,H=Math.max(560,innerHeight-60);svg.setAttribute('viewBox',`0 0 ${W} ${H}`);svg.setAttribute('height',H);
const N=D.nodes.map((n,i)=>({...n,i,x:W/2+Math.cos(i)*(W/3)*Math.random(),y:H/2+Math.sin(i)*(H/3)*Math.random(),vx:0,vy:0,r:3+Math.sqrt(n.in)*2.2}));
const L=D.links;const adj=N.map(()=>[]);for(const l of L){adj[l.s].push({j:l.t,k:l.k,out:true});adj[l.t].push({j:l.s,k:l.k,out:false})}
const NS='http://www.w3.org/2000/svg',g=(t)=>document.createElementNS(NS,t);
const gl=g('g'),gn=g('g'),gt=g('g');svg.append(gl,gn,gt);
const le=L.map(l=>{const e=g('line');e.setAttribute('stroke',l.k==='f'?'var(--f)':'var(--s)');e.setAttribute('stroke-opacity',l.k==='f'?.7:.35);e.setAttribute('stroke-width',l.k==='f'?1.4:.8);gl.append(e);return e});
const ce=N.map(n=>{const c=g('circle');c.setAttribute('r',n.r);c.setAttribute('fill',`hsl(${hue[n.folder]} 55% 50%)`);c.addEventListener('click',()=>show(n));gn.append(c);return c});
const te=N.map(n=>{const t=g('text');t.textContent=n.in>=4||n.fired>=8?n.id.split('/').pop():'';gt.append(t);return t});
function show(n){const o=adj[n.i].filter(a=>a.out&&a.k==='s').map(a=>N[a.j].id),i=adj[n.i].filter(a=>!a.out&&a.k==='s').map(a=>N[a.j].id),f=adj[n.i].filter(a=>a.k==='f').map(a=>N[a.j].id);
side.innerHTML=`<h3>${n.id}</h3><p>${n.in} point at it. Fired by ${n.fired} session(s).</p><b>Points at (${o.length})</b><ul>${o.map(x=>`<li>${x}</li>`).join('')}</ul><b>Pointed at by (${i.length})</b><ul>${i.map(x=>`<li>${x}</li>`).join('')}</ul><b>Fires with (${f.length})</b><ul>${f.map(x=>`<li>${x}</li>`).join('')}</ul>`;
ce.forEach((c,k)=>c.setAttribute('stroke',k===n.i?'var(--fg)':'var(--bg)'))}
let drag=null;svg.addEventListener('pointerdown',e=>{const p=pt(e);let best=null,bd=1e9;for(const n of N){const d=(n.x-p.x)**2+(n.y-p.y)**2;if(d<bd&&d<400){bd=d;best=n}}drag=best;if(best){best.fx=p.x;best.fy=p.y;alpha=Math.max(alpha,.3)}});
addEventListener('pointermove',e=>{if(drag){const p=pt(e);drag.fx=p.x;drag.fy=p.y;alpha=Math.max(alpha,.1)}});addEventListener('pointerup',()=>{if(drag){delete drag.fx;delete drag.fy;drag=null}});
function pt(e){const r=svg.getBoundingClientRect();return{x:(e.clientX-r.left)*W/r.width,y:(e.clientY-r.top)*H/r.height}}
let alpha=1;function tick(){if(alpha<.003)return requestAnimationFrame(tick);
for(let a=0;a<N.length;a++){const A=N[a];for(let b=a+1;b<N.length;b++){const B=N[b];let dx=B.x-A.x,dy=B.y-A.y,d2=dx*dx+dy*dy+.01;if(d2>40000)continue;const f=alpha*350/d2;dx*=f;dy*=f;A.vx-=dx;A.vy-=dy;B.vx+=dx;B.vy+=dy}}
for(const l of L){const A=N[l.s],B=N[l.t],dx=B.x-A.x,dy=B.y-A.y,d=Math.sqrt(dx*dx+dy*dy)+.01,k=alpha*(d-(l.k==='f'?70:90))/d*.03;A.vx+=dx*k;A.vy+=dy*k;B.vx-=dx*k;B.vy-=dy*k}
for(const n of N){n.vx+=(W/2-n.x)*alpha*.012;n.vy+=(H/2-n.y)*alpha*.012;n.vx*=.6;n.vy*=.6;if(n.fx!=null){n.x=n.fx;n.y=n.fy}else{n.x=Math.max(8,Math.min(W-8,n.x+n.vx));n.y=Math.max(8,Math.min(H-8,n.y+n.vy))}}
alpha*=.985;L.forEach((l,k)=>{const e=le[k];e.setAttribute('x1',N[l.s].x);e.setAttribute('y1',N[l.s].y);e.setAttribute('x2',N[l.t].x);e.setAttribute('y2',N[l.t].y)});
N.forEach((n,k)=>{ce[k].setAttribute('cx',n.x);ce[k].setAttribute('cy',n.y);te[k].setAttribute('x',n.x+n.r+2);te[k].setAttribute('y',n.y+3)});requestAnimationFrame(tick)}tick();
</script></body></html>
"""


def selftest():
    global REPO
    with tempfile.TemporaryDirectory() as d:
        r = Path(d) / "brain"
        (r / "ideas").mkdir(parents=True)
        (r / "_me" / "projects").mkdir(parents=True)
        (r / "_sleep").mkdir()
        REPO = r.parent
        (REPO / "outside.py").write_text("x", encoding="utf8")
        (r / MAP).write_text("Map. `CONTEXT.md` now. `ideas/a.md` an idea.", encoding="utf8")
        (r / "CONTEXT.md").write_text("see `ideas/a.md` and [b](ideas/b.md) and `_me/gone.md` and `plans/MAX_*.md` and `../outside.py` and `_me/projects/<name>-CLAUDE.md` and `$PSScriptRoot/x.ps1` and `tv-sub/code.py`", encoding="utf8")
        (REPO / ".gitmodules").write_text('[submodule "tv-sub"]\n\tpath = tv-sub\n', encoding="utf8")
        (REPO / "tv-sub").mkdir()
        (r / "ideas" / "a.md").write_text("parent: `b.md`; also `C:\\\\x\\\\y.md` and `_lineage.md`", encoding="utf8")
        (r / "ideas" / "b.md").write_text("budded from `a.md`", encoding="utf8")
        (r / "ideas" / "lonely.md").write_text("nobody names me", encoding="utf8")
        (r / "_lineage.md").write_text("- born", encoding="utf8")
        (r / "_me" / "projects" / "tv-x-CLAUDE.md").write_text("arm", encoding="utf8")
        e = build(r)
        c = e["CONTEXT.md"]
        assert {"ideas/a.md", "ideas/b.md", "!_me/gone.md", ">outside.py", "~_me/projects/tv-x-CLAUDE.md", ">tv-sub/code.py"} <= c, c
        assert not any("MAX_" in t or "$" in t for t in c), c
        assert e["ideas/a.md"] == {"ideas/b.md", "_lineage.md"}, e["ideas/a.md"]   # relative to the note's folder; C:\ ignored
        out = report(r, e)
        assert "ideas/lonely.md" in out and "tv-x-CLAUDE.md" not in out.split("ISLANDS")[1], out   # a diffuse edge keeps an arm off the islands
        assert "CONTEXT.md  ->  _me/gone.md" in out and "ideas/a.md  <->  ideas/b.md" in out and "no functional map" in out, out
        assert "\tsevered" in tsv(e) and "\tdiffuse" in tsv(e)
        assert degrees(e).splitlines()[1] == "ideas/a.md\t3\t2", degrees(e).splitlines()[:3]   # map, CONTEXT and b point at a; a points at b and _lineage
        (r / "_sleep" / "activation.tsv").write_text("# note\tsessions\tlast\nCONTEXT.md\t5\t2026-11-01\nideas/a.md\t4\t\nideas/b.md\t3\t\n_lineage.md\t3\t\nideas/lonely.md\t2\t\n", encoding="utf8")
        (r / "_sleep" / "coactivation.tsv").write_text("# a\tb\tsessions\nCONTEXT.md\tideas/lonely.md\t3\nCONTEXT.md\t_lineage.md\t2\nCONTEXT.md\tideas/a.md\t2\n_lineage.md\tideas/a.md\t1\n", encoding="utf8")
        act, pair = functional(r)
        out = report(r, e, act=act, pair=pair)
        assert "  3  CONTEXT.md  +  ideas/lonely.md" in out.split("UNWIRED")[1], out     # fires together, no synapse
        assert "ideas/a.md  ->  ideas/b.md" in out.split("SILENT")[1], out               # wired, both fired, never together
        dec = decoupling(e, pair)
        assert dec["CONTEXT.md"] == 0.83, dec        # structural {a, b, arm, map}, functional {lonely, _lineage, a}: 1 shared of 6
        page = html(e, act, pair)
        assert "ideas/lonely.md" in page and '"k":"f"' in page and "__DATA__" not in page
    print("selftest ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tsv", help="also write every synapse to this file")
    ap.add_argument("--html", help="also write a self-contained map page (open it in a browser; no network needed)")
    ap.add_argument("--degrees", help="also write one row per note with its in-degree and out-degree, most pointed-at first")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    edges = build(ROOT)
    act, pair = functional(ROOT)
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(ROOT, edges, a.top, act, pair))
    if a.tsv:
        Path(a.tsv).write_text(tsv(edges), encoding="utf8", newline="\n")
        print(f"WROTE      {a.tsv}")
    if a.html:
        Path(a.html).write_text(html(edges, act, pair), encoding="utf8", newline="\n")
        print(f"WROTE      {a.html}")
    if a.degrees:
        Path(a.degrees).write_text(degrees(edges), encoding="utf8", newline="\n")
        print(f"WROTE      {a.degrees}")


if __name__ == "__main__":
    sys.exit(main())
