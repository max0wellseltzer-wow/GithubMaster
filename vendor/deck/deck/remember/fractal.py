"""Graph of graphs: graphify's one flat level of communities, folded again and again until nothing merges.

    deck fractal build [REPO|DIR|memory|self|patchwork] [--json]   fold a graph into levels; write .../fractal/
    deck fractal loop [REPO]                                       build, then feed Deck's notes to graphify's work
                                                                   memory and run graphify reflect (LESSONS.md)
    deck fractal zoom NAME [--in REPO|DIR|memory|self|patchwork]    NAME at every scale: symbol, its community, theirs, ...

Level 0 is graphify's graph.json. Level 1 is its communities as nodes (graphify's own `community` when the graph
has one), linked by how many links cross between them. Every level above is a Louvain pass over the one below,
so each level is the same kind of thing as the last: a graph whose nodes are graphs.

Every level is written as a graphify-schema graph.json (graphify-out/fractal/level-K.json), so graphify reads
its own output: `graphify explain X --graph .../level-1.json`, `graphify path A B --graph ...`.

Targets:
    REPO or DIR   that folder's graphify-out/graph.json (build it first with `deck graph build REPO`)
    memory        Deck's own memory (notes, tasks, decisions, log) written as a graphify graph, then folded
    self          graphify's own source: copied to DECK_HOME/fractal/self/, graphed by graphify, then folded
    patchwork     every memory store at once, each a patch: Deck's state, every repo's CLAUDE.md and handoff notes,
                  brain's .fzm packs, ~/.claude memory, config "memory_dirs"; sewn by mentions, repos, shared words
"""
import importlib.util
import json
import math
import os
import re
import shutil
from collections import Counter, defaultdict

from deck.remember import graph, repos
from deck.base import store

MAX_LEVELS = 12
STOP = set("the a an and or of to in on for is it this that with as be by at from not no are was were has have "
           "but if then when so do does done can will would should into out up its than also only one two all any "
           "each every more most which what who how why where there here they them their we you i me my our".split())


def _out(folder: str) -> str:
    return os.path.join(folder, "graphify-out", "fractal")


# ---------- folding ----------

def _undirected(n: int, edges) -> list:
    """edges (i, j, w) -> adjacency list of {j: w}; i == j is kept as a self loop."""
    adj = [defaultdict(float) for _ in range(n)]
    for i, j, w in edges:
        if i == j:
            adj[i][i] += w
        else:
            adj[i][j] += w
            adj[j][i] += w
    return adj


def louvain_pass(adj: list, sweeps: int = 20) -> list:
    """One Louvain phase: each node moves to the neighbour community that most raises modularity.

    Deterministic (nodes in index order, ties to the lower community). Returns community per node, renumbered 0..k.
    """
    n = len(adj)
    k = [sum(w for j, w in a.items() if j != i) + 2 * a.get(i, 0.0) for i, a in enumerate(adj)]
    m2 = sum(k)
    com = list(range(n))
    if m2 == 0:
        return com
    tot = k[:]
    nb = [[(j, w) for j, w in a.items() if j != i] for i, a in enumerate(adj)]  # once, not per sweep
    still = max(1, n // 500)  # the long tail of a Louvain phase moves a handful of nodes per sweep: stop there
    for _ in range(sweeps):
        moved = 0
        for i in range(n):
            ci, ki = com[i], k[i]
            tot[ci] -= ki
            into = {}
            for j, w in nb[i]:
                c = com[j]
                into[c] = into.get(c, 0.0) + w
            best, gain = ci, into.get(ci, 0.0) - tot[ci] * ki / m2
            for c in sorted(into):
                g = into[c] - tot[c] * ki / m2
                if g > gain + 1e-12:
                    best, gain = c, g
            com[i] = best
            tot[best] += ki
            moved += best != ci
        if moved < still:
            break
    ids = {}
    return [ids.setdefault(c, len(ids)) for c in com]


def modularity(adj: list, com: list) -> float:
    k = [sum(w for j, w in a.items() if j != i) + 2 * a.get(i, 0.0) for i, a in enumerate(adj)]
    m2 = sum(k)
    if not m2:
        return 0.0
    inside, tot = defaultdict(float), defaultdict(float)
    for i, a in enumerate(adj):
        tot[com[i]] += k[i]
        for j, w in a.items():
            if com[j] == com[i]:
                inside[com[i]] += 2 * w if j == i else w
    return sum(inside[c] / m2 - (tot[c] / m2) ** 2 for c in tot)


def _aggregate(n_parent: int, com: list, edges) -> list:
    """Edges of the level above: weights summed between communities, inside weight kept as a self loop."""
    agg = defaultdict(float)
    for i, j, w in edges:
        a, b = com[i], com[j]
        agg[(min(a, b), max(a, b))] += w
    return [(a, b, w) for (a, b), w in sorted(agg.items())]


def fold(nodes: list, edges: list, first: list | None = None, names: dict | None = None) -> list:
    """nodes: [{id, label, ...}]; edges: [(i, j, w)]; first: community per node for level 1 (graphify's), if any.

    Returns levels: [{nodes: [{label, size, members, hub}], edges: [(i, j, w)], parent: [index above] | None}].
    """
    deg = Counter()
    for i, j, w in edges:
        deg[i] += w
        deg[j] += w
    level = {"nodes": [{"name": str(nd.get("label") or nd.get("id")), "label": str(nd.get("label") or nd.get("id")), "size": 1, "members": [k], "hub": k,
                        "file": nd.get("source_file", "")} for k, nd in enumerate(nodes)],
             "edges": edges, "parent": None, "q": None}
    levels = [level]
    while len(level["nodes"]) > 1 and len(levels) < MAX_LEVELS:
        adj = _undirected(len(level["nodes"]), level["edges"])
        com = first if (len(levels) == 1 and first) else louvain_pass(adj)
        if len(levels) == 1 and first:
            ids = {}
            com = [ids.setdefault(c, len(ids)) for c in com]
        k = max(com) + 1
        if k > 0.95 * len(level["nodes"]):  # (almost) nothing merged: the rest are islands with no links between
            break
        level["parent"] = com
        level["q"] = round(modularity(adj, com), 4)
        up = [{"size": 0, "members": [], "hub": None, "name": "", "label": "", "file": ""} for _ in range(k)]
        for i, c in enumerate(com):
            below = level["nodes"][i]
            u = up[c]
            u["size"] += below["size"]
            u["members"].append(i)
            if u["hub"] is None or (bool(below["file"]), deg[below["hub"]]) > (bool(u["file"]), deg[u["hub"]]):
                # the name is the most linked member that lives in a file: an outside import (os, json) never names it
                u["hub"], u["name"], u["file"] = below["hub"], below["name"], below["file"]
        for c, u in enumerate(up):
            if names and len(levels) == 1 and c in names and not u["file"]:  # graphify's name only if no file-hub
                u["name"] = names[c]
            u["label"] = u["name"] if len(u["members"]) == 1 else f"{u['name']} (+{len(u['members']) - 1})"
        level = {"nodes": up, "edges": _aggregate(k, com, level["edges"]), "parent": None, "q": None}
        levels.append(level)
    return levels


def shape(levels: list) -> dict:
    """How self-similar the folding is: branching per level, and how links scale with nodes across levels.

    branching: nodes(k) / nodes(k+1). spread: stdev/mean of log branching (0 = every level folds alike).
    link_exponent: slope of log(links) on log(nodes) across levels (links ~ nodes^x).
    """
    counts = [(len(lv["nodes"]), sum(1 for i, j, _ in lv["edges"] if i != j)) for lv in levels]
    br = [counts[k][0] / counts[k + 1][0] for k in range(len(counts) - 1) if counts[k + 1][0]]
    logs = [math.log(b) for b in br if b > 0]
    spread = None
    if len(logs) > 1:
        mean = sum(logs) / len(logs)
        spread = round(math.sqrt(sum((x - mean) ** 2 for x in logs) / len(logs)) / mean, 3) if mean else None
    pts = [(math.log(n), math.log(e)) for n, e in counts if n > 1 and e > 0]
    slope = None
    if len(pts) > 1:
        mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        den = sum((x - mx) ** 2 for x, _ in pts)
        slope = round(sum((x - mx) * (y - my) for x, y in pts) / den, 3) if den else None
    return {"levels": [{"nodes": n, "links": e} for n, e in counts], "branching": [round(b, 2) for b in br],
            "spread": spread, "link_exponent": slope}


# ---------- graphify in, graphify out ----------

def read_graphify(path: str) -> tuple:
    """graph.json -> (nodes, edges, first communities or None, community names)."""
    with open(path, encoding="utf-8") as f:
        g = json.load(f)
    nodes = g.get("nodes", [])
    index = {nd["id"]: k for k, nd in enumerate(nodes)}
    w = defaultdict(float)
    for ln in g.get("links", g.get("edges", [])):
        a, b = index.get(ln.get("source")), index.get(ln.get("target"))
        if a is not None and b is not None:
            w[(min(a, b), max(a, b))] += float(ln.get("weight") or 1.0)
    edges = [(a, b, x) for (a, b), x in sorted(w.items())]
    first, names = None, {}
    if nodes and all(isinstance(nd.get("community"), int) for nd in nodes):
        first = [nd["community"] for nd in nodes]
        ids = {}
        for nd in nodes:
            c = ids.setdefault(nd["community"], len(ids))
            if nd.get("community_name") and c not in names:
                names[c] = str(nd["community_name"])
        first = [ids[c] for c in first]
    return nodes, edges, first, names


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:60] or "x"


def write_levels(levels: list, nodes0: list, out: str) -> list:
    """Each level k >= 1 as a graphify-schema graph.json; fractal.json maps every level-0 id to its chain."""
    os.makedirs(out, exist_ok=True)
    written = []
    ids_by_level = [[nd.get("id", str(k)) for k, nd in enumerate(nodes0)]]
    for k in range(1, len(levels)):
        lv = levels[k]
        ids = [f"L{k}_{c}_{_slug(n['label'])}" for c, n in enumerate(lv["nodes"])]
        ids_by_level.append(ids)
        below = ids_by_level[k - 1]
        top = lv["parent"]
        g = {"directed": False, "multigraph": False,
             "graph": {"schema_version": 1, "graphify_version": "deck-fractal", "fractal_level": k},
             "nodes": [{"id": ids[c], "label": n["label"], "norm_label": n["label"].lower(),
                        "community": top[c] if top else 0, "community_name": "", "file_type": "fractal",
                        "source_file": n["file"], "source_location": f"level {k}", "size": n["size"],
                        "members": [below[i] for i in n["members"][:50]]} for c, n in enumerate(lv["nodes"])],
             "links": [{"source": ids[a], "target": ids[b], "relation": "links_to", "weight": w,
                        "confidence": "EXTRACTED", "confidence_score": 1.0}
                       for a, b, w in lv["edges"] if a != b],
             "hyperedges": []}
        p = os.path.join(out, f"level-{k}.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(g, f)
        written.append(p)
    chain = {}
    for i, nid in enumerate(ids_by_level[0]):
        c, path = i, []
        for k in range(len(levels) - 1):
            c = levels[k]["parent"][c]
            path.append(ids_by_level[k + 1][c])
        chain[nid] = path
    labels = {ids_by_level[k][c]: n["label"] for k in range(1, len(levels)) for c, n in enumerate(levels[k]["nodes"])}
    with open(os.path.join(out, "fractal.json"), "w", encoding="utf-8") as f:
        json.dump({"shape": shape(levels), "q": [lv["q"] for lv in levels], "chain": chain, "labels": labels}, f)
    return written


# ---------- memory as a graph ----------

def _words(text: str) -> list:
    return [w for w in re.findall(r"[a-z][a-z0-9_.-]{2,}", (text or "").lower()) if w not in STOP]


MENTION_CAP = 12


class Builder:
    """A graphify graph built from text items: each item links to the keys it names and the rare words it shares."""

    def __init__(self, version: str = "deck-memory"):
        self.nodes, self.links, self.seen, self.items, self.version = [], [], {}, [], version

    def node(self, nid, label, kind, src="deck-memory", patch=""):
        if nid not in self.seen:
            self.seen[nid] = patch
            self.nodes.append({"id": nid, "label": label, "norm_label": label.lower(), "file_type": kind,
                               "source_file": src, "source_location": "", **({"patch": patch} if patch else {})})
        return nid

    def link(self, a, b, rel):
        self.links.append({"source": a, "target": b, "relation": rel, "confidence": "EXTRACTED",
                           "confidence_score": 1.0, "weight": 1.0})

    def item(self, nid, label, kind, src, text, patch="", key=""):
        """A node with text; key (default: label) is what other items name to mention it."""
        self.node(nid, label, kind, src, patch)
        self.items.append((nid, text or "", (key or label).lower()))
        return nid

    def stitch(self) -> dict:
        keys = {k: nid for nid, _, k in self.items if len(k) > 3}
        df, bags, named, hits = Counter(), [], [], Counter()
        for nid, text, _ in self.items:
            bag = set(_words(text))
            bags.append(bag)
            df.update(bag)
            toks = set(re.findall(r"[a-z0-9][a-z0-9_.-]*[a-z0-9]", text.lower()))
            named.append([keys[t] for t in sorted(toks & keys.keys()) if keys[t] != nid])
            hits.update(named[-1])
        for (nid, _, _), ks in zip(self.items, named):  # the rarest MENTION_CAP mentions: a long text naming
            for k in sorted(ks, key=lambda x: (hits[x], x))[:MENTION_CAP]:  # hundreds of short keys made ~1M edges
                self.link(nid, k, "mentions")
        n = max(len(self.items), 1)
        for (nid, _, _), bag in zip(self.items, bags):
            rare = sorted((w for w in bag if 2 <= df[w] <= max(2, n // 10)), key=lambda w: (df[w], w))[:5]
            for w in rare:
                self.link(nid, self.node(f"word:{w}", w, "concept"), "shares")
        return {"directed": True, "multigraph": False,
                "graph": {"schema_version": 1, "graphify_version": self.version},
                "nodes": self.nodes, "links": self.links, "hyperedges": []}


def add_deck(b: Builder, s: dict, log_cap: int = 2000, patch: str = "") -> None:
    """Deck's state: notes, tasks, decisions, log entries and the tags, files, repos and authors they name."""
    for key, nt in (s.get("notes") or {}).items():
        nid = b.item(f"note:{key}", key, "episode" if key.startswith("episode-") else "note", "deck-memory/notes",
                     nt.get("text", ""), patch)
        for t in nt.get("tags") or []:
            b.link(nid, b.node(f"tag:{t}", f"#{t}", "tag"), "tagged")
        for fp in nt.get("files") or []:
            b.link(nid, b.node(f"file:{fp}", fp, "file", fp), "about")
        if nt.get("repo"):
            b.link(nid, b.node(f"repo:{nt['repo']}", nt["repo"], "repo"), "in_repo")
        if nt.get("by"):
            b.link(nid, b.node(f"who:{nt['by']}", nt["by"], "author"), "written_by")
    tasks = s.get("tasks") or []
    for t in (tasks.values() if isinstance(tasks, dict) else tasks):
        tid = str(t.get("id", ""))
        text = " ".join([t.get("title", ""), t.get("note", "") or ""] +
                        [st.get("text", "") if isinstance(st, dict) else str(st) for st in t.get("steps") or []])
        nid = b.item(f"task:{tid}", f"task {tid}: {t.get('title', '')}"[:80], "task", "deck-memory/tasks", text,
                     patch, key=f"task-{tid}")
        if t.get("project"):
            b.link(nid, b.node(f"project:{t['project']}", t["project"], "project"), "in_project")
    for k, d in enumerate(s.get("decisions") or []):
        text = d.get("text", "") if isinstance(d, dict) else str(d)
        b.item(f"decision:{k}", text[:60] or f"decision {k}", "decision", "deck-memory/decisions", text, patch,
               key=f"decision-{k}")
    for k, e in enumerate((s.get("log") or [])[-log_cap:]):
        nid = b.item(f"log:{k}", (e.get("text", "") or "")[:60], "log", "deck-memory/log", e.get("text", ""), patch,
                     key=f"log-{k}")
        if e.get("who"):
            b.link(nid, b.node(f"who:{e['who']}", e["who"], "author"), "written_by")


def memory_graph(s: dict, log_cap: int = 2000) -> dict:
    """Deck's state as a graphify graph (add_deck), stitched by mentions and shared rare words (concepts)."""
    b = Builder()
    add_deck(b, s, log_cap)
    return b.stitch()


SKIP_DIRS = {".git", "node_modules", "archived", "graphify-out", "__pycache__", ".venv", "venv"}


def _read(path: str, cap: int = 20000) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(cap)
    except OSError:
        return ""


def _md_files(root: str, want, cap: int = 100) -> list:
    """Markdown files under root that want(relpath) accepts, newest first, at most cap."""
    got = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for fn in files:
            if fn.lower().endswith(".md"):
                p = os.path.join(d, fn)
                rel = os.path.relpath(p, root).replace(os.sep, "/")
                if want(rel.lower()):
                    got.append(p)
    got.sort(key=lambda p: -os.path.getmtime(p))
    return got[:cap]


def _add_file(b: Builder, patch: str, kind: str, path: str, label: str, repo: str = "") -> None:
    stem = os.path.splitext(os.path.basename(path))[0]
    nid = b.item(f"{patch}:{label}", label, kind, label, _read(path), patch, key=stem)
    if repo:
        b.link(nid, b.node(f"repo:{repo}", repo, "repo"), "in_repo")


def add_patchwork(b: Builder, s: dict | None = None) -> dict:
    """Every memory store Deck can reach, each a patch: Deck's state, each repo's CLAUDE.md, handoff notes,
    brain's fractal-memory packs, Claude Code's own memory (~/.claude), and config "memory_dirs". -> patch: count"""
    count = Counter()

    def tally(patch):
        count[patch] = sum(1 for _, p in b.seen.items() if p == patch)

    add_deck(b, s if s is not None else store.load(), patch="deck")
    tally("deck")
    for name, root in repos.all_repos().items():
        for fn in ("CLAUDE.md", os.path.join(".claude", "CLAUDE.md")):
            if os.path.isfile(os.path.join(root, fn)):
                _add_file(b, "claude-md", "instructions", os.path.join(root, fn), f"{name}/{fn}", name)
        for p in _md_files(root, lambda rel: "handoff" in rel and "template" not in rel):
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            _add_file(b, "handoffs", "handoff", p, f"{name}/{rel}", name)
    tally("claude-md")
    tally("handoffs")
    try:
        from deck.remember import packs
        m = packs.fz()
        for pname, path in packs.packs().items():
            try:
                r, _ = packs._load(path)
                for k in r["L2"]:
                    b.item(f"brain:{pname}:{k}", k, "pack-node", f"brain/fractal-memory/packs/{pname}.fzm",
                           m.node(r, k), "brain-packs", key=k)
            except Exception as e:  # a pack fz.py cannot read
                count[f"brain-packs ({pname} skipped: {str(e)[:60]})"] = 0
    except Exception as e:  # brain not on this machine
        count["brain-packs (skipped: " + str(e)[:60] + ")"] = 0
    tally("brain-packs")
    home = os.path.expanduser("~/.claude")
    mine = [os.path.join(home, "CLAUDE.md")] if os.path.isfile(os.path.join(home, "CLAUDE.md")) else []
    projects = os.path.join(home, "projects")
    if os.path.isdir(projects):
        for proj in sorted(os.listdir(projects)):
            mem = os.path.join(projects, proj, "memory")
            if os.path.isdir(mem):
                mine += [os.path.join(mem, f) for f in sorted(os.listdir(mem)) if f.endswith(".md")]
    for p in mine:
        _add_file(b, "claude-memory", "claude-memory", p, os.path.relpath(p, home).replace(os.sep, "/"))
    tally("claude-memory")
    for name, root in repos.all_repos().items():  # graphify -> Deck: what graphify learned from Deck's feed
        lessons = os.path.join(root, "graphify-out", "reflections", "LESSONS.md")
        if os.path.isfile(lessons):
            _add_file(b, "graphify-lessons", "lessons", lessons, f"{name}/graphify-out/reflections/LESSONS.md", name)
    tally("graphify-lessons")
    for d in store.config().get("memory_dirs", []):
        d = os.path.abspath(os.path.expanduser(d))
        if os.path.isdir(d):
            for p in _md_files(d, lambda rel: True, cap=500):
                _add_file(b, "extra", "memory", p, os.path.basename(d) + "/" + os.path.relpath(p, d).replace(os.sep, "/"))
    tally("extra")
    return {k: v for k, v in count.items() if v or "skipped" in k}


def stitches(g: dict) -> dict:
    """How the patches are sewn together: links between items of two patches, and concepts shared by 2+ patches."""
    patch = {nd["id"]: nd.get("patch", "") for nd in g["nodes"]}
    direct = Counter()
    word_patches = defaultdict(set)
    for ln in g["links"]:
        a, b = patch.get(ln["source"], ""), patch.get(ln["target"], "")
        if a and b and a != b:
            direct[" + ".join(sorted((a, b)))] += 1
        if ln["target"].startswith(("word:", "repo:")) and a:
            word_patches[ln["target"]].add(a)
    shared = Counter(" + ".join(sorted(ps)) for ps in word_patches.values() if len(ps) > 1)
    return {"direct": dict(direct.most_common(10)), "shared_concepts": dict(shared.most_common(10))}


def patchwork_folder(s: dict | None = None) -> tuple:
    b = Builder("deck-patchwork")
    count = add_patchwork(b, s)
    g = b.stitch()
    folder = os.path.join(store.home(), "fractal", "patchwork")
    gf = graph.graph_file(folder)
    os.makedirs(os.path.dirname(gf), exist_ok=True)
    with open(gf, "w", encoding="utf-8") as f:
        json.dump(g, f)
    st = stitches(g)
    msg = ["patches: " + ", ".join(f"{k} {v}" for k, v in count.items()),
           "sewn by links: " + (", ".join(f"{k} {v}" for k, v in st["direct"].items()) or "none"),
           "sewn by shared words/repos: " + (", ".join(f"{k} {v}" for k, v in st["shared_concepts"].items()) or "none")]
    return folder, "\n".join(msg)


def memory_folder(s: dict | None = None) -> str:
    folder = os.path.join(store.home(), "fractal", "memory")
    gf = graph.graph_file(folder)
    os.makedirs(os.path.dirname(gf), exist_ok=True)
    with open(gf, "w", encoding="utf-8") as f:
        json.dump(memory_graph(s if s is not None else store.load()), f)
    return folder


def self_folder() -> tuple:
    """graphify's own source copied out of site-packages, then graphed by graphify. -> (folder, message)."""
    spec = importlib.util.find_spec("graphify")
    src = spec and spec.submodule_search_locations and list(spec.submodule_search_locations)[0]
    if not src:
        return "", "graphify is not importable here: pip install graphifyy (deck graph build needs it too)"
    folder = os.path.join(store.home(), "fractal", "self")
    dst = os.path.join(folder, "graphify")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return folder, graph.build(folder)


def target(name: str) -> tuple:
    """-> (folder, message)."""
    if name == "memory":
        return memory_folder(), "memory written as a graphify graph"
    if name == "self":
        return self_folder()
    if name == "patchwork":
        return patchwork_folder()
    try:  # a repo name wins over a same-named folder under the current one
        return next(iter(repos.pick(name or os.path.basename(repos.ROOT)).values())), ""
    except KeyError:
        if os.path.isdir(name):
            return os.path.abspath(name), ""
        raise


def build(folder: str) -> dict:
    gf = graph.graph_file(folder)
    if not os.path.isfile(gf):
        raise FileNotFoundError(f"no graph at {gf}: deck graph build REPO first")
    nodes, edges, first, names = read_graphify(gf)
    levels = fold(nodes, edges, first, names)
    written = write_levels(levels, nodes, _out(folder))
    if first and len(levels) > 1:
        written.append(write_labels(levels, nodes, _out(folder)))
    tops = []
    for k, lv in enumerate(levels[1:], 1):
        big = sorted(lv["nodes"], key=lambda x: -x["size"])[:3]
        tops.append({"level": k, "biggest": [f"{b['label']} [{b['size']}]" for b in big]})
    return {"folder": folder, "shape": shape(levels), "q": [lv["q"] for lv in levels[:-1]], "top": tops,
            "files": written}


def write_labels(levels: list, nodes0: list, out: str) -> str:
    """graphify's community id -> Deck's name for it (the most linked member that lives in a file), in the
    .graphify_labels.json shape graphify reads with --labels (reflect, callflow-html). graphify's own file is
    signed and left alone; this one sits beside the levels."""
    labels = {}
    for i, nd in enumerate(nodes0):
        c = nd.get("community")
        if isinstance(c, int) and str(c) not in labels:
            labels[str(c)] = levels[1]["nodes"][levels[0]["parent"][i]]["name"]
    p = os.path.join(out, "labels.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(labels, f, indent=0, sort_keys=True)
    return p


def _symbols(nodes: list) -> dict:
    """norm label -> label, for in-repo symbols long enough to be named on purpose."""
    out = {}
    for nd in nodes:
        lab = str(nd.get("label") or "")
        key = lab.lower().rstrip("()")
        if nd.get("source_file") and len(key) > 4 and re.fullmatch(r"[a-z_][a-z0-9_.]*", key):
            out.setdefault(key, lab)
    return out


def feed(folder: str, s: dict | None = None, run=None) -> dict:
    """Deck -> graphify: every Deck note that names a symbol of this graph is filed into graphify's work memory
    (`graphify save-result`), outcome `useful` when sessions used the note; then `graphify reflect` turns that
    memory into graphify-out/reflections/LESSONS.md. A note already filed (same key and time) is not filed again."""
    import subprocess
    run = run or subprocess.run
    exe = graph.graphify_bin()
    if not exe:
        return {"error": "graphify is not installed: pip install graphifyy"}
    from deck.remember import memory
    s = s if s is not None else store.load()
    with open(graph.graph_file(folder), encoding="utf-8") as f:
        syms = _symbols(json.load(f).get("nodes", []))
    ledger_p = os.path.join(_out(folder), "fed.json")
    ledger = store._read_json(ledger_p, {})
    st = memory.stats()
    mem = os.path.join(folder, "graphify-out", "memory")
    filed = useful = 0
    for key, nt in sorted((s.get("notes") or {}).items()):
        stamp = f"{key}@{nt.get('t', '')}"
        if ledger.get(key) == stamp:
            continue
        toks = set(re.findall(r"[a-z_][a-z0-9_.]*", (nt.get("text") or "").lower()))
        hit = sorted(syms[t] for t in toks if t in syms)[:8]
        if not hit:
            continue
        used = (st.get(key) or {}).get("used", 0) > 0
        cmd = [exe, "save-result", "--question", f"deck note {key}", "--answer", (nt.get("text") or "")[:4000],
               "--type", "query", "--memory-dir", mem, "--nodes", *hit] + (["--outcome", "useful"] if used else [])
        r = run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                cwd=folder)
        if r.returncode == 0:
            ledger[key] = stamp
            filed += 1
            useful += used
    os.makedirs(_out(folder), exist_ok=True)
    store._write_json(ledger_p, ledger)
    lessons = os.path.join(folder, "graphify-out", "reflections", "LESSONS.md")
    cmd = [exe, "reflect", "--memory-dir", mem, "--out", lessons, "--graph", graph.graph_file(folder)]
    labels = os.path.join(_out(folder), "labels.json")
    if os.path.isfile(labels):
        cmd += ["--labels", labels]
    r = run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
            cwd=folder) if os.path.isdir(mem) else None
    return {"filed": filed, "useful": useful, "already": len(ledger) - filed,
            "lessons": lessons if r is not None and r.returncode == 0 else "",
            "reflect_error": "" if r is None or r.returncode == 0 else (r.stderr or r.stdout).strip()[-200:]}


def zoom(name: str, folder: str) -> list:
    p = os.path.join(_out(folder), "fractal.json")
    if not os.path.isfile(p):
        raise FileNotFoundError(f"no fractal at {p}: deck fractal build first")
    with open(p, encoding="utf-8") as f:
        fr = json.load(f)
    with open(graph.graph_file(folder), encoding="utf-8") as f:
        g = json.load(f)
    want = graph._norm(name)
    hits = [nd for nd in g["nodes"] if want and (want == graph._norm(nd.get("label", "")) or want == nd["id"])]
    hits = hits or [nd for nd in g["nodes"] if want and want in graph._norm(nd.get("label", ""))][:3]
    out = []
    for nd in hits[:3]:
        out.append(f"{nd.get('label')}  {nd.get('source_file', '')}:{nd.get('source_location', '')}")
        for k, up in enumerate(fr["chain"].get(nd["id"], []), 1):
            out.append(f"{'  ' * k}level {k}: {fr['labels'].get(up, up)}")
    return out or [f"(no node in {graph.graph_file(folder)} matches {name})"]


def _text(r: dict) -> str:
    sh = r["shape"]
    rows = [f"{r['folder']}", "level  nodes  links  modularity"]
    for k, lv in enumerate(sh["levels"]):
        q = r["q"][k] if k < len(r["q"]) else None
        rows.append(f"{k:5}  {lv['nodes']:5}  {lv['links']:5}  {'' if q is None else q}")
    rows.append(f"branching {sh['branching']}  spread {sh['spread']}  link exponent {sh['link_exponent']}")
    rows += [f"level {t['level']}: " + ", ".join(t["biggest"]) for t in r["top"]]
    rows.append(f"wrote {len(r['files'])} levels to {_out(r['folder'])} (graphify reads them: --graph level-K.json)")
    return "\n".join(rows)


def cli(a: list) -> int:
    a = list(a)
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    where = graph._flag(a, "--in")
    sub, a = (a[0] if a else "help"), a[1:]
    try:
        if sub == "build":
            folder, msg = target(a[0] if a else "")
            if not folder:
                print(msg)
                return 1
            if msg:
                print(msg)
            r = build(folder)
            print(json.dumps(r) if as_json else _text(r))
            return 0
        if sub == "loop":
            folder, msg = target(a[0] if a else "")
            r = build(folder)
            f = feed(folder)
            if as_json:
                print(json.dumps({"build": r, "feed": f}))
            else:
                print(_text(r))
                if f.get("error"):
                    print(f["error"])
                    return 1
                print(f"fed graphify: {f['filed']} notes filed ({f['useful']} useful), {f['already']} filed before")
                print(f"graphify lessons: {f['lessons'] or 'none (' + (f['reflect_error'] or 'no note names a symbol') + ')'}")
                print("deck reads them back: deck fractal build patchwork")
            return 0
        if sub == "zoom" and a:
            if where in ("memory", "self", "patchwork"):  # read what build wrote; do not rebuild
                folder = os.path.join(store.home(), "fractal", where)
            else:
                folder, _ = target(where)
            print("\n".join(zoom(" ".join(a), folder)))
            return 0
    except (FileNotFoundError, KeyError) as e:
        print(str(e).strip("'\""))
        return 1
    print("deck fractal build [REPO|DIR|memory|self|patchwork] | loop [REPO] | zoom NAME [--in REPO|DIR|memory|self|patchwork]   (--json)")
    return 2
