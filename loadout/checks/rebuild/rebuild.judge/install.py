"""Install the judge (judge_check.py): before a pull request is merged, a reviewer that sees only the change says what
redoes an existing file or could be simpler.

    python <GithubMaster>/loadout/checks/rebuild/rebuild.judge/install.py <repo>
    python install.py --selftest

Needs dupes.graph installed first: it uses its file walk, its names and its allowed list. Wires one hook that acts only when a
session merges a pull request or marks one ready. Until 2026-12-26 it ran at every commit from config/checks.txt: that line is
taken out. Safe to run again. It spends tokens (one model call a pull request), so no start installs it: what it costs, and how
its quality was tested, is in judge_check.py's docstring.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import settings_merge  # noqa: E402

FILE = "judge_check.py"
EVENTS = {"PreToolUse": "Bash|PowerShell|mcp__.*merge_pull_request"}


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    if not (repo / ".claude" / "hooks" / "dupes_guard.py").is_file():
        raise SystemExit("REFUSED: rebuild.judge needs dupes.graph installed first.")
    checks = repo / "config" / "checks.txt"
    if checks.is_file() and FILE in (text := checks.read_text(encoding="utf-8")):
        checks.write_text("".join(row for row in text.splitlines(True) if FILE not in row), encoding="utf-8")
    settings_merge.kit(HERE, repo, FILE, EVENTS)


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
        assert new == ['.claude/hooks/hookkit.py', '.claude/hooks/judge_check.py'], new
        wired = json.loads(made[".claude/settings.json"])["hooks"]["PreToolUse"]
        assert [g["matcher"] for g in wired if FILE in json.dumps(g)] == [EVENTS["PreToolUse"]], wired
        install(repo)
        assert tree() == made, "a second run changed something"
        (repo / "config" / "checks.txt").write_text(f"mine\npython .claude/hooks/{FILE}\n", encoding="utf-8")
        install(repo)
        assert (repo / "config" / "checks.txt").read_text(encoding="utf-8") == "mine\n", "the old line at every commit is still there"
        (repo / "config" / "checks.txt").unlink()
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
