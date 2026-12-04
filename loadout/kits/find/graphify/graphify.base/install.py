"""Give a repo graphify: the code graph, kept true by hooks so nobody runs graphify by hand, and the
graph as MCP tools for Claude sessions (.mcp.json; other servers there are kept).

    python <GithubMaster>/loadout/kits/find/graphify/graphify.base/install.py <repo> [--no-graph]

Needs graphify installed (uv tool) and git initialised. --no-graph writes the config only.
Two things keep the graph true: graphify's own git hooks rebuild it after a commit, checkout or merge, and
graph_fresh.py (a SessionStart hook) rebuilds it when it is behind and puts those git hooks back if git
stopped running them. Archive folders are left out of the graph (.graphifyignore): what is archived is not
what exists, and a session asking the graph must not be answered with it.

.mcp.json stays at the repo root under that name: it is the one place Claude Code reads a project's MCP
servers from. It names a program that is started with every session, so sessions are denied Edit and Write
on it; only this installer (settings_merge.mcp_server) changes it. The program it names is graph_serve.py,
copied beside the other hooks: it finds the python graphify was installed with on this PC, so the same .mcp.json
works for any user, on Windows, Linux and in a cloud session (it named C:/Users/Max/... until 2026-11-24).
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

GRAPHIFY_PY = Path.home() / "AppData/Roaming/uv/tools/graphifyy/Scripts/python.exe"
# no path of one PC: Claude Code starts a project's servers in the project folder (seen live 2026-11-24, with and
# without CLAUDE_PROJECT_DIR set), and graph_serve.py finds graphify's python itself
SERVER = {"command": "python", "args": ["-B", "${CLAUDE_PROJECT_DIR:-.}/.claude/hooks/graph_serve.py"]}
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/graph_fresh.py"'
ARCHIVES = ["archived/", "archive/", "90-archive/"]


def install(repo: Path, build: bool = True) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    (repo / ".claude" / "hooks").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "graph_serve.py", repo / ".claude" / "hooks" / "graph_serve.py")
    settings_merge.mcp_server(repo, "graphify", SERVER)
    settings_merge.ignore(repo, ["graphify-out/"], "graphify.base: the graph is rebuilt, never committed")
    # .gitattributes: graphify's hook install writes it (its merge driver), at install or at a later session start
    settings_merge.allow_new(repo, [".mcp.json", ".graphifyignore", ".gitattributes"], "graphify.base")
    settings_merge.append_lines(repo / ".graphifyignore", ARCHIVES, "# added by graphify.base: not in the graph")
    dest = repo / ".claude" / "hooks" / "graph_fresh.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "graph_fresh.py", dest)
    # .mcp.json names a program Claude Code starts with every session, so a session may not rewrite it
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         ["Edit(.mcp.json)", "Write(.mcp.json)"])
    if build:
        subprocess.run(["graphify", "update", ".", "--force"], cwd=repo, check=True)   # --force: archived code leaves now
        subprocess.run(["graphify", "hook", "install"], cwd=repo, check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--no-graph", action="store_true")
    a = ap.parse_args()
    install(a.repo, not a.no_graph)
    print("graphify.base installed")
