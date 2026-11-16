"""Give a repo graphify: the code graph, a git hook that rebuilds it after each commit, and the
graph as MCP tools for Claude sessions (.mcp.json; other servers there are kept).

    python C:/GithubMaster/loadout/kits/graphify/graphify.base/install.py <repo> [--no-graph]

Needs graphify installed (uv tool) and git initialised. --no-graph writes the config only.
"""

import argparse
import subprocess
import sys
from pathlib import Path

G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

GRAPHIFY_PY = Path.home() / "AppData/Roaming/uv/tools/graphifyy/Scripts/python.exe"


def install(repo: Path, build: bool = True) -> None:
    repo = Path(repo).resolve()
    graph = (repo / "graphify-out/graph.json").as_posix()
    settings_merge.mcp_server(repo, "graphify", {"command": GRAPHIFY_PY.as_posix(),
                                                 "args": ["-m", "graphify.serve", graph]})
    settings_merge.ignore(repo, ["graphify-out/"], "graphify.base: the graph is rebuilt, never committed")
    settings_merge.allow_new(repo, [".mcp.json"], "graphify.base")
    if build:
        subprocess.run(["graphify", "update", "."], cwd=repo, check=True)
        subprocess.run(["graphify", "hook", "install"], cwd=repo, check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--no-graph", action="store_true")
    a = ap.parse_args()
    install(a.repo, not a.no_graph)
    print("graphify.base installed")
