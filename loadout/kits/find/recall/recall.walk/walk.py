"""recall.walk: a Personalized PageRank walk over graphify's graph from the nodes a question names.

    python walk.py "question words" [--repo .] [-n 10]      prints `path:Lnn  label  score`, best first
    python walk.py --selftest

The question's words are matched to node labels (case-folded, whole label, 3 characters or more); the matched nodes are the
restart set, each weighted by 1 / how many nodes share its label. The walk is the power iteration of PageRank with restart
(alpha 0.15, 30 rounds) on graphify-out/graph.json taken as undirected, edges weighted by their `weight`. The top nodes that
are not themselves in the question are printed with the file and line they live at, for the packer to cut chunks from;
a node two links away from a named one ranks by the paths that lead to it, which a one-hop lookup cannot see. Silent (prints
nothing, exit 1) when no word names a node or the graph is missing. Stdlib only, one process a question.
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

ALPHA, ROUNDS = 0.15, 30
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")


def load(repo: Path) -> dict:
    return json.loads((Path(repo) / "graphify-out" / "graph.json").read_text(encoding="utf-8"))


def walk(graph: dict, question: str, n: int = 10) -> list:
    """[(score, node)] best first, the question's own nodes left out."""
    nodes = {x["id"]: x for x in graph["nodes"]}
    names = collections.defaultdict(list)
    for node in nodes.values():
        names[str(node.get("norm_label") or node.get("label", "")).lower()].append(node["id"])
    seeds = {}
    for word in {w.lower() for w in WORD.findall(question)}:
        for i in names.get(word, []):
            seeds[i] = 1 / len(names[word])
    if not seeds:
        return []
    total = sum(seeds.values())
    restart = {i: w / total for i, w in seeds.items()}
    near = collections.defaultdict(list)
    for link in graph.get("links", graph.get("edges", [])):
        a, b, w = link.get("source"), link.get("target"), float(link.get("weight", 1.0) or 1.0)
        if a in nodes and b in nodes:
            near[a].append((b, w))
            near[b].append((a, w))
    rank = dict(restart)
    for _ in range(ROUNDS):
        nxt = {i: ALPHA * p for i, p in restart.items()}
        for i, p in rank.items():
            out = sum(w for _, w in near[i])
            for j, w in near[i]:
                nxt[j] = nxt.get(j, 0.0) + (1 - ALPHA) * p * w / out
            if not near[i]:
                nxt[i] = nxt.get(i, 0.0) + (1 - ALPHA) * p
        rank = nxt
    return sorted(((s, nodes[i]) for i, s in rank.items() if i not in seeds), key=lambda x: (-x[0], x[1]["id"]))[:n]


def show(found: list) -> str:
    return "\n".join(f"{x.get('source_file', '?')}:{x.get('source_location', '')}  {x.get('label', x['id'])}  {s:.4f}" for s, x in found)


def selftest() -> int:
    node = lambda i, f: {"id": i, "label": i.capitalize(), "norm_label": i, "source_file": f, "source_location": "L1"}   # noqa: E731
    link = lambda a, b: {"source": a, "target": b, "weight": 1.0}   # noqa: E731
    graph = {"nodes": [node(i, f"{i}.py") for i in ("alpha", "beta", "gamma", "delta", "island", "hub")] + [node(f"leaf{k}", "x.py") for k in range(6)],
             "links": [link("alpha", "beta"), link("beta", "gamma"), link("gamma", "delta"), link("island", "hub")] + [link("hub", f"leaf{k}") for k in range(6)]}
    order = [x["id"] for _, x in walk(graph, "what does alpha do")]
    bad = []
    bad += [f"one hop not first: {order}"] * (order[:1] != ["beta"])
    bad += [f"two hops not found: {order}"] * (order[:3] != ["beta", "gamma", "delta"])
    bad += ["other component reached"] * any(i in order for i in ("island", "hub"))
    bad += ["seed listed"] * ("alpha" in order)
    bad += ["spoke with no named node"] * (walk(graph, "nothing here at all") != [] or walk(graph, "an of") != [])
    bad += ["show is wrong"] * (not show(walk(graph, "alpha", 1)).startswith("beta.py:L1  Beta  "))
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("recall.walk FAILED" if bad else "recall.walk OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    repo = Path(args[args.index("--repo") + 1]) if "--repo" in args else Path(".")
    top = int(args[args.index("-n") + 1]) if "-n" in args else 10
    words = [a for k, a in enumerate(args) if a not in ("--repo", "-n") and (k == 0 or args[k - 1] not in ("--repo", "-n"))]
    try:
        found = walk(load(repo), " ".join(words), top)
    except (OSError, ValueError, KeyError):
        found = []
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(show(found), end="\n" if found else "")
    sys.exit(0 if found else 1)
