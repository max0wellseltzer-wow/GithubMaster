"""graph_status - is a repo's code graph behind its code, and rebuild it when the owner says yes.

    python -B <GithubMaster>/loadout/skills/health/graph-freshness/graph_status.py <repo>            # read only
    python -B <GithubMaster>/loadout/skills/health/graph-freshness/graph_status.py <repo> --rebuild  # rebuilds now
    python -B <GithubMaster>/loadout/skills/health/graph-freshness/graph_status.py --selftest

It loads graph_fresh (graphify.base's session-start hook) and points its paths at <repo>, so the same rules
decide: "behind" is stale(), and --rebuild is rebuild(), which keeps the old graph when a rebuild loses more
than half the nodes. Exit 0 when fresh or rebuilt, 1 when behind or the rebuild was kept back, 2 on a refusal.
Standard library only.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
SOURCE = LOADOUT / "kits" / "find" / "graphify" / "graphify.base" / "graph_fresh.py"


def load_for(repo: Path):
    """graph_fresh, with its module paths moved from the checkout it lives in to repo."""
    spec = importlib.util.spec_from_file_location("graph_fresh", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    root = repo.resolve()
    module.ROOT = root
    module.OUT = root / "graphify-out"
    module.GRAPH = module.OUT / "graph.json"
    module.LOCK = module.OUT / ".fresh.lock"
    module.KEPT = module.OUT / ".fresh.kept.json"
    module.REFUSED = module.OUT / ".fresh.refused"
    return module


def run_rebuild(module, before: int) -> int:
    """Rebuild once and say what came of it. Returns the exit code."""
    try:
        module.rebuild()
    except OSError as error:
        print(f"REFUSED: the rebuild could not start: {error}")
        return 2
    fault = module.REFUSED.read_text(encoding="utf-8") if module.REFUSED.is_file() else ""
    if fault:
        print(f"KEPT OLD GRAPH ({before} nodes): {fault}")
        return 1
    print(f"REBUILT: {module.nodes()} nodes (was {before})")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    repo = Path(argv[0])
    if not (repo / ".git").exists():
        print(f"REFUSED: {repo} is not a git checkout")
        return 2
    module = load_for(repo)
    why = module.stale()
    if "--rebuild" not in argv:
        if why:
            print(f"BEHIND: {why}. The graph has {module.nodes()} nodes.")
            return 1
        print(f"FRESH: the graph has {module.nodes()} nodes and nothing changed after it.")
        return 0
    if not why:
        print("FRESH: nothing to rebuild.")
        return 0
    if module.LOCK.exists():
        print("REFUSED: a rebuild is already running (its lock file is there). Try again after it ends.")
        return 2
    return run_rebuild(module, module.nodes())


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        code = repo / "tool.py"
        code.write_text("x = 1\n", encoding="utf-8")
        module = load_for(repo)
        module.OUT.mkdir(parents=True, exist_ok=True)
        module.GRAPH.write_text(json.dumps({"nodes": [{"id": 1}, {"id": 2}, {"id": 3}]}), encoding="utf-8")
        now = time.time()
        os.utime(code, (now - 100, now - 100))
        os.utime(module.GRAPH, (now, now))
        if module.stale():
            bad.append("a graph newer than every file was called behind")
        if module.nodes() != 3:
            bad.append("nodes() did not count the 3 nodes")
        os.utime(code, (now + 100, now + 100))
        if "changed after" not in module.stale():
            bad.append("a code file changed after the graph was not seen")
    print("\n".join(bad) or "selftest: ok (fresh graph and a graph left behind both told right)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
