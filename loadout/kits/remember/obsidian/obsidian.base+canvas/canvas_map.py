"""SessionStart hook: draw the repo for Obsidian as architecture.canvas, from graphify's graph. One box per code
file with what its docstring says it is, grouped by folder, and an arrow where one file uses another; the MOST
most connected files. Installed by obsidian.base+canvas as .claude/hooks/canvas_map.py. Prints nothing, so it
costs a session no tokens. `canvas_map.py <repo>` draws another repo by hand. It reads the same graph, and skips the same folders, as graph_map.py.
draw() is the one canvas writer here: the bench draws GithubMaster's own pieces with it.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = None if HERE.parent.name == ".claude" else next((p for p in HERE.parents if p.name == "loadout"), None)   # in GithubMaster; installed (in .claude/hooks), None: all sits beside HERE and no folder above is asked
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge                                         # the one lookup: a piece by its name, at any depth
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece(n)) for n in ('graphify.base+map',)] if LOADOUT else [])   # installed, then in GithubMaster
import graph_map  # noqa: E402

MOST = 60
WIDE, HIGH, GAP = 300, 70, 20


def draw(groups: dict, arrows) -> dict:
    """A canvas of boxes in columns, one column per group: {label: [(id, text)]}, and (from id, to id) arrows."""
    nodes, left = [], 0
    for label, boxes in groups.items():
        nodes.append({"id": "group:" + label, "type": "group", "label": label, "x": left - GAP, "y": -3 * GAP,
                      "width": WIDE + 2 * GAP, "height": len(boxes) * (HIGH + GAP) + 3 * GAP})
        nodes += [{"id": key, "type": "text", "text": text, "x": left, "y": row * (HIGH + GAP), "width": WIDE,
                   "height": HIGH} for row, (key, text) in enumerate(boxes)]
        left += WIDE + 5 * GAP
    have = {node["id"] for node in nodes}
    return {"nodes": nodes, "edges": [
        {"id": f"arrow{count}", "fromNode": a, "fromSide": "right", "toNode": b, "toSide": "left"}
        for count, (a, b) in enumerate(sorted(set(arrows))) if a in have and b in have and a != b]}


def build(graph_file: Path, skip: tuple) -> dict:
    graph = json.loads(graph_file.read_text(encoding="utf-8"))
    home = {node["id"]: str(node.get("source_file") or "").replace("\\", "/") for node in graph.get("nodes", [])}
    code = {file for node in graph["nodes"] if node.get("file_type") == "code"
            for file in [home[node["id"]]] if file and not file.startswith(skip)}
    says = {home[node["id"]]: str(node.get("label"))[:70] for node in graph["nodes"]
            if node.get("file_type") == "rationale" and node.get("source_location") == "L1"}
    uses = {(home.get(link.get("source")), home.get(link.get("target"))) for link in graph.get("links", [])}
    uses = {(a, b) for a, b in uses if a in code and b in code and a != b}
    busy = Counter({file: sum(file in pair for pair in uses) for file in sorted(code)})   # a file nothing uses stays
    groups = defaultdict(list)
    for file in sorted(file for file, _ in busy.most_common(MOST)):
        folder, _, name = file.rpartition("/")
        groups[folder or "."].append((file, f"**{name}**\n{says.get(file, '')}"))
    return draw(groups, uses)


if __name__ == "__main__":
    # As a hook: no arguments, the repo is the one this copy is installed in. By hand: `canvas_map.py <repo>` draws
    # that repo, so running GithubMaster's own copy never writes the picture into GithubMaster instead.
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir() else graph_map.ROOT
    try:
        (root / "architecture.canvas").write_text(
            json.dumps(build(root / "graphify-out" / "graph.json", graph_map.SKIP), indent=1), encoding="utf-8")
    except Exception:                               # a picture that cannot be drawn must never stop a session
        pass
