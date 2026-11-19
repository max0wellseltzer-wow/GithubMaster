"""SessionStart hook: print what already exists in this repo, from graphify's graph, so a session knows
before it builds. Installed by graphify.base+map as .claude/hooks/graph_map.py. Standard library only.

First, what the repo is, from the first words of its README. Then one line per code file, most connected
first: the folder, the file, what its first docstring says it is
for, and the functions and classes in it. At most CAP bytes; what does not fit is counted, and the session
is told how to ask the graph for it. Before printing it waits for graph_fresh.py (graphify.base) to bring
the graph up to date, so the map is as fresh as the files and costs no model call.

Printed when a session starts, and again after a clear or a compaction, which take it out of what the
session holds. Not when a session is resumed or forked: it still holds the map it was given, and the whole
map again is CAP bytes paid twice (said). Those get one line that says how to ask the graph.

    --selftest
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
GRAPH = ROOT / "graphify-out" / "graph.json"
HOME = GRAPH      # the graph of the checkout this file is in: a new git worktree is mapped from it until its own is built
CAP = 8_000
NAMES = 8         # functions and classes named per file: what a file is for is said first, so fewer names are needed
SKIP = ("archived/", "graphify-out/", "scratch/", "node_modules/")
INTRO = ("WHAT ALREADY EXISTS HERE (code graph, {files} code files, {notes} notes). Before you create a file, "
         "a function or a class, find it below or ask: `graphify query \"<words>\"`, `graphify explain <name>`, "
         "`graphify affected <name>` (what a change would touch). Extend what exists. Do not build a second one.")
AGAIN = ("The map of what already exists is printed when a session starts, and after a clear or a compaction: not "
         "again when a session is resumed. Before you create a file, a function or a class, ask the graph: "
         "`graphify query \"<words>\"`, `graphify explain <name>`. Extend what exists. Do not build a second one.")


def about() -> list:
    """What this repo is, in the first words of its own README, so a session is told what it is in before
    it is shown the names in it. Nothing if there is no README."""
    readme = ROOT / "README.md"
    blocks = readme.read_text(encoding="utf-8", errors="replace").split("\n\n") if readme.is_file() else []
    for block in blocks:
        said = " ".join(line.strip() for line in block.splitlines() if line.strip())
        if said and said[0] not in "#|`<!-":
            return ["THIS REPO: " + said[:300] + "  README.md says what to do first here: read it before other work."]
    return []


def about() -> list:
    """What this repo is, in the first words of its own README, so a session is told what it is in before
    it is shown the names in it. Nothing if there is no README."""
    readme = ROOT / "README.md"
    blocks = readme.read_text(encoding="utf-8", errors="replace").split("\n\n") if readme.is_file() else []
    for block in blocks:
        said = " ".join(line.strip() for line in block.splitlines() if line.strip())
        if said and said[0] not in "#|`<!-":
            return ["THIS REPO: " + said[:300] + "  README.md says what to do first here: read it before other work."]
    return []


def build() -> str:
    held = next((path for path in (GRAPH, HOME) if path.is_file()), None)
    if not held:
        return "No code graph yet: run `graphify update .` (the map of what already exists is printed from it)."
    graph = json.loads(held.read_text(encoding="utf-8"))
    degree: Counter = Counter()
    for link in graph.get("links", []):
        degree[link.get("source")] += 1
        degree[link.get("target")] += 1
    names, purpose, weight, notes = defaultdict(list), {}, Counter(), 0
    for node in graph.get("nodes", []):
        source, label = str(node.get("source_file") or "").replace("\\", "/"), str(node.get("label") or "")
        if not source or source.startswith(SKIP):
            continue
        kind = node.get("file_type")
        if kind == "document":
            notes += label == source.rsplit("/", 1)[-1]
        elif kind == "rationale" and node.get("source_location") == "L1":
            purpose[source] = label.split(". ")[0].rstrip(".:,…�")[:110]
        elif kind == "code":
            weight[source] += degree[node.get("id")]
            if not label.endswith(source.rsplit("/", 1)[-1]):      # the file's own node is not a name in it
                names[source].append((degree[node.get("id")], label))
    out, used, left, last = [], 0, 0, None
    files = sorted(weight, key=lambda source: (-weight[source], source))
    for source in files:
        folder, _, name = source.rpartition("/")
        listed = [label for _, label in sorted(names[source], reverse=True)[:NAMES]]
        more = len(names[source]) - len(listed)
        line = (f"  {name}" + (f" - {purpose[source]}" if source in purpose else "")
                + (": " + ", ".join(listed) + (f" (+{more})" if more > 0 else "") if listed else ""))
        head = [] if folder == last else [(folder or ".") + "/"]
        cost = sum(len(text.encode()) + 1 for text in head + [line])
        if used + cost > CAP - 900:        # the two opening lines are the rest
            left += 1
            continue
        out += head + [line]
        used, last = used + cost, folder
    tail = [f"(+{left} more files not shown: ask the graph)"] if left else []
    tail += [] if held == GRAPH else ["(This is the main checkout's map: this worktree's own graph is still being built.)"]
    return "\n".join(about() + [INTRO.format(files=len(files), notes=notes)] + out + tail)


def said(event: dict) -> str:
    """What one SessionStart is told. A session that is resumed or forked still holds the map it was given
    when it started, so it is not given the whole map again: measured on 2026-11-17, 23 sessions were resumed
    24 times, about 8,000 characters each time. A start, a clear and a compaction get the map."""
    return AGAIN if event.get("source") in ("resume", "fork") else build()


def selftest() -> int:
    import tempfile
    global GRAPH, HOME
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        GRAPH = HOME = Path(tmp) / "graph.json"
        GRAPH.write_text(json.dumps({"links": [], "nodes": [{"id": "n", "label": "load_prices()", "file_type": "code",
                                                             "source_file": "src/app/price_store.py"}]}), encoding="utf-8")
        for source in ("startup", "clear", "compact", None):
            if "price_store.py: load_prices()" not in said({"source": source} if source else {}):
                problems.append(f"a session was not given the map (source: {source})")
        for source in ("resume", "fork"):
            if "load_prices" in said({"source": source}) or "graphify query" not in said({"source": source}):
                problems.append(f"a {source} was given the whole map again, or was not told how to ask the graph")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("GRAPH MAP " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except ValueError:
        event = {}
    event = event if isinstance(event, dict) else {}
    try:
        if event.get("source") not in ("resume", "fork"):      # those print no map, so they have no graph to wait for
            sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "graphify.base")]   # installed, or where it lives
            import graph_fresh
            GRAPH = graph_fresh.aim(event) / "graphify-out" / "graph.json"    # the session's checkout: a git worktree has its own
            graph_fresh.keep()         # its own hook prints what happened; here it only has to be finished
    except Exception:
        pass
    try:
        print(said(event))
    except Exception as error:                      # a broken map must never stop a session from starting
        print(f"(code map unavailable: {type(error).__name__}: {error})")
