"""graphify.base, plus a map of what already exists printed at every session start.

    python "<GithubMaster>/loadout/kits/find/graphify/graphify.base+map/install.py" <repo> [--no-graph]

Installs graphify.base first (the graph, the post-commit rebuild, the MCP server), then graph_map.py as a
SessionStart hook. The map is the cheap half of stopping duplicates: a session that has been shown what
exists has no excuse to build it again. guards/dupes/dupes.graph is the half that refuses.

Notes are in the graph without a model call: `graphify update` reads markdown structurally (headings,
links, the header block), so a note that links to another note or names a file is connected to it.
"""

import argparse
import importlib.util
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/graph_map.py"'


def base():
    spec = importlib.util.spec_from_file_location("graphify_base", settings_merge.find_piece("graphify.base") / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install(repo: Path, build: bool = True) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    base().install(repo, build)
    dest = repo / ".claude" / "hooks" / "graph_map.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "graph_map.py", dest)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--no-graph", action="store_true")
    a = ap.parse_args()
    install(a.repo, not a.no_graph)
    print("graphify.base+map installed")
