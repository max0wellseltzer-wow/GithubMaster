"""memory.base, plus each note tied to the files it names: a session meets a file's notes when it touches it.

    python <GithubMaster>/loadout/kits/remember/memory/memory.graph/install.py <repo>
    python install.py --selftest

Needs memory.base installed first (its memory.py and config/memory-types.txt). Copies memory_links.py to
.claude/hooks/ and adds one SessionStart hook that rebuilds .claude/rules/memory/ (path-scoped rules, loaded
only when a matching file is read or edited) and, where graphify.base keeps a graph, the memory nodes in it.
Install it after graphify.base, so its hook runs after the graph is kept fresh. What it ties and how:
memory_links.py's docstring. .claude/rules/memory/ is rebuilt, never committed. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

FILE, RULES = ".claude/hooks/memory_links.py", ".claude/rules/memory/"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}" --start'


def install(repo: Path) -> None:
    if not Path(repo).is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.")
    repo = Path(repo).resolve()
    if not (repo / ".claude" / "hooks" / "memory.py").is_file():
        raise SystemExit("REFUSED: memory.graph needs memory.base installed first.")
    shutil.copyfile(HERE / "memory_links.py", repo / FILE)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])
    settings_merge.ignore(repo, [RULES], "memory.graph: the notes tied to each file, rebuilt at every session start")
    sys.path.insert(0, str(repo / ".claude" / "hooks"))
    import memory_links
    memory_links.write(repo)



def selftest() -> int:
    import json
    import runpy
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        runpy.run_path(str(HERE.parent / "memory.base" / "install.py"))["install"](repo)
        (repo / "src").mkdir()
        (repo / "src" / "core.py").write_text("x = 1\n", encoding="utf-8")
        note = repo / "memory" / "decisions" / "2026" / "01_pick-core.md"
        note.parent.mkdir(parents=True)
        note.write_text("---\ntype: decisions\ndate: 2026-11-01T10:00:00Z\nsources:\n  - src/core.py\n---\n# pick-core\n\nWhy.\n",
                        encoding="utf-8")
        install(repo)
        rule = repo / ".claude" / "rules" / "memory" / "src_core.py.md"
        assert rule.is_file(), "memory_links.write left no rule in .claude/rules/memory/"
        rule_text = rule.read_text(encoding="utf-8")
        assert '"src/core.py"' in rule_text and "pick-core" in rule_text, rule_text
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'memory.py', 'memory_links.py', 'secrets_write.py'], list(hooks.iterdir())
        assert (hooks / "memory_links.py").read_bytes() == (HERE / "memory_links.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PreToolUse', 'SessionStart'], cfg["hooks"]
        assert "memory_links.py" in json.dumps(cfg["hooks"]["SessionStart"]), cfg["hooks"]
        assert "decisions = memory/decisions" in (repo / "config" / "memory-types.txt").read_text(encoding="utf-8")
        assert ".claude/rules/memory/" in (repo / ".gitignore").read_text(encoding="utf-8")
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)                                   # safe to run again: nothing changes
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap
        ghost = repo / "ghost"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists()
    print("selftest ok")
    return 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.graph installed")
