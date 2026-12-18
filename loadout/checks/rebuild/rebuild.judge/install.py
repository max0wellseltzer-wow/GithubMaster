"""Install the judge (judge_check.py): a small model says whether a new code file redoes an existing one.

    python <GithubMaster>/loadout/checks/rebuild/rebuild.judge/install.py <repo>

Needs dupes.graph installed first: the check uses its file walk, its names and its allowed list. Adds one
line to config/checks.txt (and the gate, if it is not there). Safe to run again.
It spends tokens (one small call when a session ends with new code files), so no start installs it:
what it costs and why nothing cheaper works is in judge_check.py's docstring.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import settings_merge  # noqa: E402

def install(repo: Path) -> None:
    settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py").add(
        repo, HERE / "judge_check.py", "rebuild.judge", needs=("dupes_guard.py", "dupes.graph"))
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its one small-model call (hookkit.ask)


def selftest() -> int:
    import importlib.util
    import json
    import tempfile
    spec = importlib.util.spec_from_file_location("dupes_graph_install", HERE.parents[2] / "guards" / "dupes" / "dupes.graph" / "install.py")
    graph = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(graph)
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {"graphify": {}}}), encoding="utf-8")
        def tree() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
        bare = Path(t) / "bare"
        bare.mkdir()
        before = tree()
        try:
            install(bare)
        except SystemExit as stop:
            assert str(stop.code).startswith("REFUSED"), stop.code
        else:
            raise AssertionError("installed without dupes.graph")
        assert tree() == before and not list(bare.iterdir())
        graph.install(repo)
        base = set(tree())
        install(repo)
        made = tree()
        new = sorted(set(made) - base)
        assert new == ['.claude/hooks/check_gate.py', '.claude/hooks/hookkit.py', '.claude/hooks/judge_check.py', 'config/checks.txt'], new
        assert "rebuild.judge" in made["config/checks.txt"].decode(), made["config/checks.txt"]
        install(repo)
        assert tree() == made, "a second run changed something"
        ghost = repo / "ghost-dir"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop.code).startswith("REFUSED"), stop.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and tree() == made
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rebuild.judge installed")
