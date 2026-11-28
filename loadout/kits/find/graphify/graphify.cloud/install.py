"""graphify.cloud: graphify's MCP server (query_graph, get_neighbors, ...) working on Linux and in cloud sessions.

    python "<GithubMaster>/loadout/kits/find/graphify/graphify.cloud/install.py" <folder> [--build]
    python "<GithubMaster>/loadout/kits/find/graphify/graphify.cloud/install.py" --selftest

The repo's own .mcp.json names Max's Windows python (C:/Users/Max/...), so in the cloud the server never
started; and the cloud's graphify had no `mcp` extra (fix: uv tool install --force 'graphifyy[mcp]').
graphify.base's graph_serve.py (from another session, on master) lets .mcp.json start the server on any PC; this
piece is for the cases a project .mcp.json cannot cover: a multi-repo cloud folder, and no approval prompt.
It finds the python graphify runs on (graph_serve's own finder) and registers one server per repo:
  - <folder> is a repo: server "graphify"; <folder> holds repos (a multi-repo cloud session): "graphify-<repo>"
  - always in local scope (~/.claude.json, projects[<folder>].mcpServers): it needs no approval (a project
    .mcp.json server waits "pending approval" even when enabledMcpjsonServers names it, seen 2026-11-25)
    and it wins over a project .mcp.json of the same name. No .mcp.json is ever written (they are
    edit-denied in Max's settings). ~/.claude.json is per machine: run again on each new container
--build builds each repo's graph that is missing (GithubMaster ~4 s, brain ~75 s) and hides graphify-out/
in that clone's .git/info/exclude. Safe to run again.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path


def mcp_python() -> str:
    """The python graphify runs on (graphify.base's graph_serve finds it, on any PC), checked to hold `mcp`."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "graphify.base"))
    import graph_serve
    py = graph_serve.graphify_python(Path.home(), shutil.which("graphify"))
    if not py:
        raise SystemExit("MISSING graphify: uv tool install 'graphifyy[mcp]'")
    if subprocess.run([py, "-c", "import mcp, graphify.serve"], capture_output=True).returncode:
        raise SystemExit(f"MISSING mcp for graphify ({py}): uv tool install --force 'graphifyy[mcp]'")
    return py


def tracked(folder: Path, name: str) -> bool:
    return subprocess.run(["git", "-C", str(folder), "ls-files", "--error-unmatch", name],
                          capture_output=True).returncode == 0


def repos_in(folder: Path) -> list:
    """The folder itself when it is a repo with files of its own, else the repos directly inside it."""
    own = subprocess.run(["git", "-C", str(folder), "ls-files"], capture_output=True, text=True)
    if (folder / ".git").exists() and own.returncode == 0 and own.stdout.strip():
        return [folder]
    return sorted(c for c in folder.iterdir() if c.is_dir() and (c / ".git").exists())


def build(repo: Path) -> str:
    exclude = repo / ".git" / "info" / "exclude"
    if exclude.parent.is_dir() and "graphify-out/" not in (exclude.read_text() if exclude.is_file() else ""):
        with exclude.open("a", encoding="utf-8") as f:
            f.write("graphify-out/\n")
    if (repo / "graphify-out" / "graph.json").is_file():
        return "kept"
    done = subprocess.run(["graphify", "update", ".", "--force"], cwd=repo, capture_output=True)
    return "built" if (repo / "graphify-out" / "graph.json").is_file() else f"FAILED (exit {done.returncode})"


def install(folder: Path, py: str, home: Path, do_build: bool = False) -> list:
    folder = folder.resolve()
    repos = repos_in(folder)
    if not repos:
        raise SystemExit(f"REFUSED: {folder} is not a repo and holds none")
    said = []
    servers = {}
    for repo in repos:
        if do_build:
            said.append(f"graph      {repo.name}: {build(repo)}")
        name = "graphify" if repo == folder else f"graphify-{repo.name.lower()}"
        servers[name] = {"type": "stdio", "command": py,
                         "args": ["-m", "graphify.serve", (repo / "graphify-out" / "graph.json").as_posix()]}
    conf = home / ".claude.json"           # local scope: needs no approval, wins over a project .mcp.json
    data = json.loads(conf.read_text(encoding="utf-8")) if conf.is_file() else {}
    data.setdefault("projects", {}).setdefault(folder.as_posix(), {}).setdefault("mcpServers", {}).update(servers)
    tmp = conf.with_suffix(".graphify-tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(conf)
    left = " (the tracked .mcp.json is left as it is)" if tracked(folder, ".mcp.json") else ""
    said.append(f"local      {', '.join(servers)} in {conf}{left}")
    return said


def selftest() -> int:
    import tempfile
    py = sys.executable
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        home = t / "home"
        home.mkdir()
        one = t / "one"                                      # a repo whose .mcp.json is tracked: local scope
        one.mkdir()
        (one / ".mcp.json").write_text('{"mcpServers": {"graphify": {"command": "C:/x.exe"}}}')
        g = ["git", "-C", str(one)]
        subprocess.run([*g, "init", "-q"])
        subprocess.run([*g, "add", ".mcp.json"])
        install(one, py, home)
        local = json.loads((home / ".claude.json").read_text())["projects"][one.resolve().as_posix()]["mcpServers"]
        assert local["graphify"]["command"] == py, local
        assert "C:/x.exe" in (one / ".mcp.json").read_text()          # the tracked file is untouched
        many = t / "many"                                     # a folder of repos: one server per repo
        for r in ("Alpha", "beta"):
            (many / r).mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(many / r)])
        install(many, py, home)
        install(many, py, home)                               # twice: nothing doubled
        m = json.loads((home / ".claude.json").read_text())["projects"][many.resolve().as_posix()]["mcpServers"]
        assert set(m) == {"graphify-alpha", "graphify-beta"}, m
        assert m["graphify-beta"]["args"][-1].endswith("beta/graphify-out/graph.json")
        assert not (many / ".mcp.json").exists()               # no .mcp.json written
    print("selftest ok")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        sys.exit(selftest())
    if not args or args[0].startswith("--"):
        sys.exit(__doc__)
    for line in install(Path(args[0]), mcp_python(), Path.home(), "--build" in args):
        print(line)
