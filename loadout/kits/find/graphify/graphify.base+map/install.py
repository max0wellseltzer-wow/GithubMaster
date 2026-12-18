"""graphify.base, plus a map of what already exists printed at every session start.

    python "<GithubMaster>/loadout/kits/find/graphify/graphify.base+map/install.py" <repo> [--no-graph]
    python install.py --selftest

Installs graphify.base first (the graph, the post-commit rebuild, the MCP server), then graph_map.py as the
one SessionStart hook for the graph: it runs graph_fresh.py's check and prints its line, then the map
(graph_fresh.py stays installed, for git's rebuild and the tools that load it by path). The map is the cheap half of stopping duplicates: a session that has been shown what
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


# hooks this piece takes out on purpose, because one of its own does their work: the bench reads this line and does
# not count their going as a drop (workshop/bench/benchGHM.py replaced()).
REPLACES = ["graph_fresh.py"]


def install(repo: Path, build: bool = True) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    base().install(repo, build)
    for name in REPLACES:
        settings_merge.unhook(repo, name, None)    # graph_map.py runs graph_fresh's start check itself (task 9)
    dest = repo / ".claude" / "hooks" / "graph_map.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "graph_map.py", dest)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo, build=False)
        hooks = repo / ".claude" / "hooks"
        assert (hooks / "graph_map.py").read_bytes() == (HERE / "graph_map.py").read_bytes()
        assert (hooks / "graph_fresh.py").is_file() and (repo / ".mcp.json").is_file()   # graphify.base came first
        groups = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        assert [g["hooks"][0]["command"] for g in groups] == [HOOK]       # one graph hook: the map runs the fresh check
        before = {p.name: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo, build=False)                       # twice is safe: nothing changes
        assert before == {p.name: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    with tempfile.TemporaryDirectory() as t:
        ghost = Path(t) / "ghost-dir"
        try:
            install(ghost, build=False)
        except SystemExit as e:
            assert str(e.code).startswith("REFUSED"), e.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and not list(Path(t).iterdir()), "refusal left something behind"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--no-graph", action="store_true")
    a = ap.parse_args()
    install(a.repo, not a.no_graph)
    print("graphify.base+map installed")
