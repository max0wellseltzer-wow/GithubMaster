"""graphify.cloud: graphify's MCP server (query_graph, get_neighbors, ...) working on Linux and in cloud sessions.

    python "<GithubMaster>/loadout/kits/find/graphify/graphify.cloud/install.py" <folder> [--build] [--no-mcp]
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
--no-mcp registers no server and takes out the ones this piece registered (cloudGHM passes it when the preset holds
graphify.nomcp): the graphs are still built, and `graphify query` works from the shell.
--build builds each repo's graph that is missing (GithubMaster ~4 s) and hides graphify-out/ in that clone's
.git/info/exclude. Safe to run again. The servers are registered first, and all the builds together get
BUILD_SECONDS (a build still running then is stopped, and the repos after it are left):
on 2026-12-03 brain's graph (25,000 files, over 5 minutes) outlasted the cloud setup's time limit, and because
registering came after every build, the session had no server for any repo. A graph left unbuilt is built in the
background by graphify.base's session-start hook (graph_fresh.py).
"""

import json
import shutil
import subprocess
import sys
import time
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


BUILD_SECONDS = 120      # for all the repos together, in a setup script that has a time limit of its own


def build(repo: Path, command: tuple = ("graphify", "update", ".", "--force"), seconds: int = BUILD_SECONDS) -> str:
    exclude = repo / ".git" / "info" / "exclude"
    if exclude.parent.is_dir() and "graphify-out/" not in (exclude.read_text(encoding="utf-8", errors="replace") if exclude.is_file() else ""):
        with exclude.open("a", encoding="utf-8") as f:
            f.write("graphify-out/\n")
    if (repo / "graphify-out" / "graph.json").is_file():
        return "kept"
    left = "LEFT (the builds' time was up): the session start builds it in the background"
    if seconds <= 0:
        return left                                    # not started: a build killed at once leaves half a graphify-out/
    try:
        done = subprocess.run(list(command), cwd=repo, capture_output=True, timeout=seconds)
    except subprocess.TimeoutExpired:
        return left
    return "built" if (repo / "graphify-out" / "graph.json").is_file() else f"FAILED (exit {done.returncode})"


def install(folder: Path, py: str, home: Path, do_build: bool = False, build=build, mcp: bool = True) -> list:
    folder = folder.resolve()
    repos = repos_in(folder)
    if not repos:
        raise SystemExit(f"REFUSED: {folder} is not a repo and holds none")
    said = []
    servers = {}
    for repo in repos:
        name = "graphify" if repo == folder else f"graphify-{repo.name.lower()}"
        servers[name] = {"type": "stdio", "command": py,
                         "args": ["-m", "graphify.serve", (repo / "graphify-out" / "graph.json").as_posix()]}
    conf = home / ".claude.json"           # local scope: needs no approval, wins over a project .mcp.json
    data = json.loads(conf.read_text(encoding="utf-8")) if conf.is_file() else {}
    have = data.setdefault("projects", {}).setdefault(folder.as_posix(), {}).setdefault("mcpServers", {})
    if mcp:
        have.update(servers)
    else:   # --no-mcp: a preset with graphify.nomcp asks the graph from the shell; servers rode in every request (-22% $)
        for name in [n for n in have if n in servers]:
            del have[name]
    tmp = conf.with_suffix(".graphify-tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(conf)
    left = " (the tracked .mcp.json is left as it is)" if tracked(folder, ".mcp.json") else ""
    said.append(f"local      {', '.join(servers)} in {conf}{left}" if mcp else f"no MCP     graphify servers kept out of {conf} (--no-mcp)")
    end = time.monotonic() + BUILD_SECONDS
    return said + [f"graph      {repo.name}: {build(repo, seconds=min(BUILD_SECONDS, end - time.monotonic()))}" for repo in repos if do_build]
    # min: (now + 120) - now is not always 120 in floats. Where the clock had not moved yet (Windows moves it every 16 ms) the
    # first build was given 120.00000000000006 s, and this file's own selftest failed on that in CI (2026-12-05).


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
        install(one, py, home, mcp=False)
        gone = json.loads((home / ".claude.json").read_text())["projects"][one.resolve().as_posix()]["mcpServers"]
        assert "graphify" not in gone, gone
        install(one, py, home)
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
        late = t / "late"                                     # the servers are registered before any graph is built
        (late / "r").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(late / "r")])
        known = []
        said = install(late, py, home, True, build=lambda repo, seconds: known.append(late.resolve().as_posix() in json.loads(
            (home / ".claude.json").read_text())["projects"]) or "kept")
        assert known == [True], "a build ran before its server was registered: a cut build leaves no server"
        (late / "q").mkdir()                                  # all the builds share one time: the second gets what the first left
        subprocess.run(["git", "init", "-q", str(late / "q")])
        given = []
        install(late, py, home, True, build=lambda repo, seconds: given.append(seconds) or time.sleep(0.05) or "kept")
        assert len(given) == 2 and given[1] < given[0] <= BUILD_SECONDS + 0.001, f"each build was given its own full time: {given}"
        assert any(line.startswith("graph ") for line in said), said
        slow = t / "slow"                                     # a build over its time is stopped and told, not waited for
        slow.mkdir()
        assert build(slow, [py, "-c", "import time; time.sleep(30)"], 1).startswith("LEFT"), "a build past its time was waited for"
        ran = slow / "ran"                                    # no time left: the build is not started at all
        assert build(slow, [py, "-c", f"open({str(ran)!r}, 'w').close(); import time; time.sleep(5)"], 0).startswith("LEFT")
        assert not ran.exists(), "with its time used up, a build was started and killed (a half-made graphify-out/)"
        # what the line says, what is kept, and what a build reports
        assert any("tracked .mcp.json is left as it is" in line for line in install(one, py, home)), "a tracked .mcp.json was not said to be left"
        assert not any(".mcp.json" in line for line in install(many, py, home)), "an untracked .mcp.json was claimed"
        assert tracked(one, ".mcp.json") is True and tracked(one, "nothing.json") is False
        conf = home / ".claude.json"
        data = json.loads(conf.read_text())
        data["theme"], data["projects"]["/elsewhere"] = "dark", {"mcpServers": {"x": {}}}
        conf.write_text(json.dumps(data))
        install(one, py, home)
        after = json.loads(conf.read_text())
        assert after["theme"] == "dark" and after["projects"]["/elsewhere"] == {"mcpServers": {"x": {}}}, "the owner's own settings were lost"
        assert "\n  " in conf.read_text() and not conf.with_suffix(".graphify-tmp").exists(), "the file was not written whole and indented"
        nest = t / "nest"                                     # a repo with no file of its own, holding repos: one server each
        (nest / "inner").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(nest)])
        subprocess.run(["git", "init", "-q", str(nest / "inner")])
        assert repos_in(nest) == [nest / "inner"], repos_in(nest)
        assert repos_in(one) == [one], repos_in(one)
        done = t / "done"                                     # a graph already there is kept; one made is built; none made is FAILED
        (done / ".git" / "info").mkdir(parents=True)
        (done / "graphify-out").mkdir()
        (done / "graphify-out" / "graph.json").write_text("{}")
        assert build(done, [py, "-c", "1"], 5) == "kept"
        (done / "graphify-out" / "graph.json").unlink()
        made = [py, "-c", "import pathlib;pathlib.Path('graphify-out/graph.json').write_text('{}')"]
        assert build(done, made, 5) == "built"
        assert (done / ".git" / "info" / "exclude").read_text().count("graphify-out/") == 1, "graphify-out/ was not hidden from git once"
        (done / "graphify-out" / "graph.json").unlink()
        build(done, [py, "-c", "1"], 5)
        assert (done / ".git" / "info" / "exclude").read_text().count("graphify-out/") == 1, "graphify-out/ was hidden twice"
        assert build(done, [py, "-c", "import sys;sys.exit(3)"], 5) == "FAILED (exit 3)"
        assert build(done, [py, "-c", "1"], -1).startswith("LEFT"), "a build with no time left was started"
        bare = t / "bare"                                     # no repo and none inside: refused, and the config not touched
        bare.mkdir()
        try:
            install(bare, py, home)
            raise AssertionError("a folder with no repo was installed")
        except SystemExit as stop:
            assert "REFUSED" in str(stop)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        sys.exit(selftest())
    if not args or args[0].startswith("--"):
        sys.exit(__doc__)
    for line in install(Path(args[0]), mcp_python(), Path.home(), "--build" in args, mcp="--no-mcp" not in args):
        print(line)
