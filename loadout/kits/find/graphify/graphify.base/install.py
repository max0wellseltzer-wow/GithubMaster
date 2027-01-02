"""Give a repo graphify: the code graph, kept true by hooks so nobody runs graphify by hand, and the
graph as MCP tools for Claude sessions (.mcp.json; other servers there are kept).

    python <GithubMaster>/loadout/kits/find/graphify/graphify.base/install.py <repo> [--no-graph]

Needs graphify installed (uv tool) and git initialised. --no-graph writes the config only. The first graph is
built by graph_fresh.py in the background and waited for WAIT seconds (GHM_GRAPH_WAIT); a bigger repo's goes on
building after the install, so `ghm apply` never stops at its time limit on a graph (build_graph).
Two things keep the graph true: graphify's own git hooks rebuild it after a commit, checkout or merge, and
graph_fresh.py (a SessionStart hook) rebuilds it when it is behind and puts those git hooks back if git
stopped running them. Archive folders are left out of the graph (.graphifyignore): what is archived is not
what exists, and a session asking the graph must not be answered with it.

.mcp.json stays at the repo root under that name: it is the one place Claude Code reads a project's MCP
servers from. It names a program that is started with every session, so sessions are denied Edit and Write
on it; only this installer (settings_merge.mcp_server) changes it. The program it names is graph_serve.py,
copied beside the other hooks: it finds the python graphify was installed with on this PC, so the same .mcp.json
works for any user, on Windows, Linux and in a cloud session (it named C:/Users/Max/... until 2026-11-24).
No server is written where the workspace's recorded preset (.claude/preset.txt) holds graphify.nomcp (no_server):
a stack applied again over that preset put it back at every session start. A preset that wants the server, applied
over one that holds graphify.nomcp, writes preset.txt only after its pieces: apply it once more to get the server.
A server and graph_serve.py already written back there are taken out again (graphify.nomcp's install).
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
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
# a kept copy of the graph (graphify-out-old/, 2027-01-02): 1,934 of 40,084 nodes were the old graph read as code,
# it stood untracked at the root, and `git stash -u` hung walking it
COPIES = ["graphify-out-*/"]
WAIT = 300        # seconds the install waits for the first graph; a longer build goes on in the background


def no_server(repo: Path) -> str:
    """The preset the workspace records (.claude/preset.txt) when it holds graphify.nomcp, else ''. A stack applied
    again over such a preset (`ghm fix` at a session start re-applies config/stack.txt) wrote the server back, and
    every later session loaded graphify's 15 tools (2026-12-31: brain, maestro-companions, skill-maestro and
    science-personas, all spark-long). A preset that holds graphify.nomcp has the last word on the server."""
    record = Path(repo) / ".claude" / "preset.txt"
    try:
        name = record.read_text(encoding="utf-8").splitlines()[0].strip()
        sys.path.insert(0, str(G / "presets"))
        import presetGHM
        pieces = presetGHM.presets().get(name, {}).get("pieces", [])
    except (OSError, IndexError, ValueError, SystemExit, ImportError):
        return ""
    return name if any(str(piece).split()[:1] == ["graphify.nomcp"] or str(piece).split()[0].endswith("/graphify.nomcp")
                       for piece in pieces if str(piece).split()) else ""


def install(repo: Path, build: bool = True) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    (repo / ".claude" / "hooks").mkdir(parents=True, exist_ok=True)
    held = no_server(repo)
    if held:                           # and one written back before this fix is taken out again (graphify.nomcp's own)
        gone = settings_merge.piece(HERE.parent / "graphify.nomcp" / "install.py").install(repo)
        print(f"graphify.base: no MCP server{' (taken back out)' * gone}: this workspace's preset {held} holds graphify.nomcp")
    else:
        shutil.copyfile(HERE / "graph_serve.py", repo / ".claude" / "hooks" / "graph_serve.py")
        settings_merge.mcp_server(repo, "graphify", SERVER)
    settings_merge.ignore(repo, ["graphify-out/", *COPIES], "graphify.base: the graph is rebuilt, never committed")
    # .gitattributes: graphify's hook install writes it (its merge driver), at install or at a later session start
    settings_merge.allow_new(repo, [".mcp.json", ".graphifyignore", ".gitattributes"], "graphify.base")
    settings_merge.append_lines(repo / ".graphifyignore", ARCHIVES + COPIES, "# added by graphify.base: not in the graph", repo=repo)
    dest = repo / ".claude" / "hooks" / "graph_fresh.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "graph_fresh.py", dest)
    # .mcp.json names a program Claude Code starts with every session, so a session may not rewrite it
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         ["Edit(.mcp.json)", "Write(.mcp.json)"])
    if build:
        # a prototype from `ghm new` has no git yet: its git hooks wait, and graph_fresh.py (SessionStart) puts them
        # in once a `git init` has run, so the apply no longer stops here at 3 of 12 pieces (2026-12-19)
        if not shutil.which("graphify"):
            # a new PC: `ghm go` ended in a traceback at 3 of 13 pieces, the other ten never installed (2026-12-26)
            print("graphify.base: the graphify program is not installed, so the code graph waits. The rest is in place. "
                  "Then: ghm ready --install-tools, and ghm apply once more")
            return
        if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=repo, capture_output=True).returncode == 0:
            subprocess.run(["graphify", "hook", "install"], cwd=repo, check=True)
        else:
            print("graphify.base: no git here yet, so graphify's git hooks wait; graph_fresh.py adds them after git init")
        print(build_graph(repo))


def build_graph(repo: Path, wait: float | None = None) -> str:
    """The graph built through the repo's own graph_fresh.py, in the background (one build at a time on the PC,
    stopped with its workers past graph_fresh's LONGEST), waited for at most `wait` seconds (GHM_GRAPH_WAIT,
    else WAIT). A huge repo is left building and the apply goes on: `ghm apply` stopped at 1800 s on one while
    graphify kept running (2026-12-11). A build that failed stops the install, as `graphify update` did."""
    wait = float(os.environ.get("GHM_GRAPH_WAIT") or WAIT) if wait is None else wait
    fresh, out = repo / ".claude" / "hooks" / "graph_fresh.py", repo / "graphify-out"
    subprocess.run([sys.executable, "-S", "-B", str(fresh), "--after-git", str(repo)], cwd=repo,
                   stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    started, lock, nap = time.time(), out / ".fresh.lock", 0.02
    while lock.is_file() and time.time() - started < wait:
        time.sleep(nap)             # 20 ms, doubling to 0.5 s: a small repo's graph is there in a tenth of a second
        nap = min(nap * 2, 0.5)
    refused, deferred = out / ".fresh.refused", out / ".fresh.deferred"
    if lock.is_file():
        return (f"graph: still building after {wait:.0f} s; it goes on in the background, and every session start "
                "says when it is there")
    if refused.is_file():
        raise SystemExit(f"REFUSED: the code graph was not built: {refused.read_text(encoding='utf-8', errors='replace')}")
    if deferred.is_file():
        return "graph: waits for another heavy job on this PC; the next session start or commit builds it"
    return "graph: built" if (out / "graph.json").is_file() else "graph: graphify built nothing here (no code it reads)"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--no-graph", action="store_true")
    a = ap.parse_args()
    install(a.repo, not a.no_graph)
    print("graphify.base installed")
