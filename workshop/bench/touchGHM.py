"""touchGHM.py: which pieces touch a file or a function (idea #19, PIECES <-> graphify), and the stacks that hold them.

    python -B workshop/bench/touchGHM.py <file path | function name> [--depth 2] [--graph graphify-out/graph.json]
    python -B workshop/bench/touchGHM.py --selftest

It reads graphify's graph.json: the nodes defined in X (a file path, or a function's label with or without "()"),
then, as `graphify affected` does, every node with an edge into those, `--depth` hops back. Each node's source file is
mapped to its piece: the nearest folder above it under loadout/ that holds an install.py. Then the stacks in
loadout/stacks/*.txt that name each piece. A graph built at another commit than HEAD is said first (the graph can be
stale: IDEAS.md #8). Reads only. Cost every session: 0 (on demand). Measured: not measured.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

GM = Path(__file__).resolve().parents[2]


def match(nodes: list, x: str) -> set:
    want = x.replace("\\", "/").strip()
    bare = want[:-2] if want.endswith("()") else want
    return {n["id"] for n in nodes if str(n.get("source_file", "")).endswith(want) and "/" in want
            or n.get("label") in (bare, bare + "()", "." + bare + "()")}


def affected(graph: dict, start: set, depth: int) -> set:
    into = defaultdict(set)
    for e in graph.get("links") or graph.get("edges") or []:
        into[e["target"]].add(e["source"])
    seen, edge = set(start), set(start)
    for _ in range(depth):
        edge = {s for t in edge for s in into.get(t, ())} - seen
        seen |= edge
    return seen


def piece_of(repo: Path, source: str) -> str | None:
    p = Path(source)
    if not p.parts or p.parts[0] != "loadout":
        return None
    for parent in [p.parent, *p.parent.parents]:
        if parent == Path("loadout") or parent == Path("."):
            return None
        if (repo / parent / "install.py").is_file():
            return parent.relative_to("loadout").as_posix()
    return None


def stacks_naming(repo: Path, piece: str) -> list:
    return sorted(f.stem for f in (repo / "loadout/stacks").glob("*.txt")
                  if any(line.split("#")[0].strip().split(" ")[0] == piece for line in f.read_text(encoding="utf-8").splitlines()))


def touch(repo: Path, graph: dict, x: str, depth: int = 2) -> list:
    nodes = graph.get("nodes", [])
    start = match(nodes, x)
    if not start:
        return [f"NO NODE for {x!r} in the graph (a file path with a /, or a function name)"]
    src = {n["id"]: n.get("source_file", "") for n in nodes}
    files = {src[i] for i in affected(graph, start, depth) if src.get(i)}
    pieces = sorted({p for f in files if (p := piece_of(repo, f))})
    lines = [f"{x}: {len(start)} nodes, {len(files)} files within {depth} hops back, {len(pieces)} pieces"]
    lines += [f"  {p}   stacks: {', '.join(stacks_naming(repo, p)) or 'none'}" for p in pieces]
    return lines


def freshness(repo: Path, graph: dict) -> str:
    built = str(graph.get("built_at_commit") or "")
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    return "" if not built or head.startswith(built) or built.startswith(head) else \
        f"NOTE: graph built at {built[:10]}, HEAD is {head[:10]}: a piece added since is not seen"


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        for d in ("loadout/kits/a/a.one", "loadout/kits/b/b.two", "loadout/stacks"):
            (repo / d).mkdir(parents=True)
        (repo / "loadout/kits/a/a.one/install.py").write_text("")
        (repo / "loadout/kits/b/b.two/install.py").write_text("")
        (repo / "loadout/stacks/s.txt").write_text("# s\nkits/a/a.one\n")
        graph = {"nodes": [{"id": "lib", "label": "helper()", "source_file": "loadout/kits/hookkit.py"},
                           {"id": "one", "label": "run()", "source_file": "loadout/kits/a/a.one/one.py"},
                           {"id": "two", "label": "go()", "source_file": "loadout/kits/b/b.two/sub/two.py"},
                           {"id": "far", "label": "far()", "source_file": "loadout/kits/b/b.two/far.py"}],
                 "links": [{"source": "one", "target": "lib"}, {"source": "two", "target": "one"}, {"source": "far", "target": "two"}]}
        one = touch(repo, graph, "helper", 1)
        two = touch(repo, graph, "loadout/kits/hookkit.py", 2)
        assert one[1:] == ["  kits/a/a.one   stacks: s"], one              # one hop: only the direct caller's piece
        assert two[1:] == ["  kits/a/a.one   stacks: s", "  kits/b/b.two   stacks: none"], two
        assert touch(repo, graph, "nothing")[0].startswith("NO NODE")
        assert main(["helper", "--graph", str(repo / "none.json")]) == 2       # a clone with no graph is told how to get one
        assert piece_of(repo, "workshop/x.py") is None and piece_of(repo, "loadout/kits/hookkit.py") is None
    print("touchGHM selftest OK")
    return 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv[:-1] else d  # noqa: E731
    words = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--depth", "--graph"))]
    if not words:
        print(__doc__)
        return 2
    path = Path(opt("--graph", GM / "graphify-out/graph.json"))
    if not path.is_file():
        print(f"REFUSED: no code graph at {path.as_posix()}. It is built, not committed: `graphify update . --force` in the clone, then ask again")
        return 2
    graph = json.loads(path.read_text(encoding="utf-8"))
    note = freshness(GM, graph)
    print("\n".join(([note] if note else []) + touch(GM, graph, words[0], int(opt("--depth", 2)))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
