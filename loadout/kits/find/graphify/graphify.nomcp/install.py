"""Keep graphify's code graph and the hooks that keep it true, but take its MCP server out of a repo's sessions.

    python <GithubMaster>/loadout/kits/find/graphify/graphify.nomcp/install.py <repo>
    python install.py --selftest

Removes the "graphify" server from .mcp.json (other servers are kept) and its program, .claude/hooks/graph_serve.py.
graph_fresh.py, graphify's git hooks and graphify-out/ stay: the fractal card index is built from graph.json, and
`graphify query` still works from the shell. Stack it after graphify.base.
Why, bench 2026-11-25..27 (workshop/research/2026-11-25_harness-stacking, kit/run_big.py): 6 graded steps on a copy
of GithubMaster itself (~640 files), lean-long applied. Sonnet, 5 runs each: with the server 29/30 steps, 597k tokens,
$0.217 (medians); without it 30/30, 589k, $0.169 (-22%). Haiku, 3 runs each: 18/18 both, 891k -> 847k tokens (-5%).
An earlier 5-run sonnet set without the server and the graph hook: 30/30 vs 29/30, -14% $, -29% time. On the
12-module test repo, 10-17% less. The server's tools ride in every request and the sessions rarely called them.
Safe to run again.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

NAME = "graphify"


def install(repo: Path) -> bool:
    """True when a server was taken out."""
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"graphify.nomcp: {repo} is not a folder; nothing changed")
    target, removed = repo / ".mcp.json", False
    if target.is_file():
        config = json.loads(target.read_text(encoding="utf-8-sig"))
        if NAME in config.get("mcpServers", {}):
            del config["mcpServers"][NAME]
            target.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
            removed = True
    (repo / ".claude" / "hooks" / "graph_serve.py").unlink(missing_ok=True)
    return removed


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    base = settings_merge.piece(HERE.parent / "graphify.base" / "install.py")
    base.install(repo, build=False)
    settings_merge.mcp_server(repo, "other", {"command": "x"})
    first, again = install(repo), install(repo)
    servers = json.loads((repo / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    hooks = json.dumps(json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"])
    bad += ["the graphify server is still in .mcp.json"] * (NAME in servers)
    bad += ["another server was taken out"] * ("other" not in servers)
    bad += ["the first run did not say it removed it, or the second said it did"] * (not first or again)
    bad += ["graph_serve.py is still there"] * (repo / ".claude/hooks/graph_serve.py").exists()
    bad += ["the graph hook went too"] * ("graph_fresh.py" not in hooks or not (repo / ".claude/hooks/graph_fresh.py").is_file())
    # a stack applied again over a preset that holds this piece (`ghm fix` at a session start) must not bring the
    # server back (2026-12-31, four workspaces); one whose preset does not hold it still gets the server
    for name, want in (("spark-long", False), ("frugal", True)):
        held = Path(tempfile.mkdtemp())
        (held / ".claude").mkdir()
        (held / ".claude" / "preset.txt").write_text(name + "\n", encoding="utf-8")
        base.install(held, build=False)
        mcp = held / ".mcp.json"
        got = mcp.is_file() and NAME in json.loads(mcp.read_text(encoding="utf-8")).get("mcpServers", {})
        bad += [f"graphify.base over preset {name}: server {'missing' if want else 'written back'}"] * (got != want)
        bad += [f"graphify.base over preset {name}: graph_serve.py {'missing' if want else 'copied'}"] * (
            (held / ".claude/hooks/graph_serve.py").is_file() != want)
    # a server a stack already wrote back (before graphify.base knew) is taken out by the next apply over spark-long
    (held / ".claude" / "preset.txt").write_text("spark-long\n", encoding="utf-8")
    base.install(held, build=False)
    bad += ["a server written back before the fix stayed"] * (NAME in json.loads((held / ".mcp.json").read_text(encoding="utf-8")).get("mcpServers", {}))
    bad += ["graph_serve.py written back before the fix stayed"] * (held / ".claude/hooks/graph_serve.py").is_file()
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("GRAPHIFY NOMCP FAILED" if bad else "GRAPHIFY NOMCP OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit("usage: install.py <repo>   |   install.py --selftest")
    print("graphify.nomcp: " + ("server taken out" if install(settings_merge.repo_arg(sys.argv[1:], __doc__)) else "no graphify server was there"))
