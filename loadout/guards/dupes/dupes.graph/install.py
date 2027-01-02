"""Install the duplicate guard (dupes_guard.py): no second copy of a file, folder, function or class the repo has,
and no new folder,
command, setting or dependency before the ones that exist were looked at.

    python <GithubMaster>/loadout/guards/dupes/dupes.graph/install.py <repo>
    python install.py --selftest

Needs graphify.base (or graphify.base+map) installed first: what exists is read from its graph. Creates
config/twins-allowed.txt, empty, which sessions cannot edit: a deliberate twin is one line Max adds there.
What it refuses and what it cannot catch: dupes_guard.py's docstring. Its verdict half is two checks,
checks/dupes/dupes.clones and checks/rebuild/rebuild.island. Safe to run again; it only adds.

On a workspace that has the older guard, the Stop hook that guard carried is retired: install
dupes.clones for the check that replaced it.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILE = ".claude/hooks/dupes_guard.py"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}"'
MATCH = "Edit|Write|MultiEdit|Bash|PowerShell"
LIST = "config/twins-allowed.txt"


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    mcp = repo / ".mcp.json"
    if not (mcp.is_file() and "graphify" in json.loads(mcp.read_text(encoding="utf-8")).get("mcpServers", {})):
        raise SystemExit("REFUSED: dupes.graph needs graphify.base installed first.")
    dest = repo / FILE
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "dupes_guard.py", dest)
    settings_merge.unhook(repo, 'dupes_guard.py" --stop')
    settings_merge.append_lines(repo / LIST, [
        f"# One name, file or folder pattern per line: a twin {settings_merge.owner()} decided to allow. Sessions cannot edit this file."], repo=repo)
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [LIST], repo=repo)
    settings_merge.allow_new(repo, [LIST], "dupes.graph")
    settings_merge.rewire(repo, HOOK, {"PreToolUse": MATCH})      # an older install did not read the shell (2026-12-26)
    settings_merge.merge(repo, {
        "PreToolUse": [{"matcher": MATCH, "hooks": [{"type": "command", "command": HOOK}]}],
    }, [f"Edit({LIST})", f"Write({LIST})", f"Edit({FILE})", f"Write({FILE})"])


def selftest() -> int:
    import json
    import tempfile
    want = ['config/allowed-new.txt', 'config/do-not-edit.txt', 'config/twins-allowed.txt', '.claude/hooks/dupes_guard.py', '.claude/settings.json', '.mcp.json']
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {"graphify": {}}}), encoding="utf-8")
        def tree() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
        before = set(tree())
        install(repo)
        made = tree()
        assert sorted(set(made) - before) == sorted(set(want) - before), sorted(made)
        assert (repo / ".claude" / "hooks" / 'dupes_guard.py').read_text(encoding="utf-8") == (HERE / 'dupes_guard.py').read_text(encoding="utf-8")
        hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        assert 'dupes_guard.py' in json.dumps(hooks), hooks
        assert sorted(hooks) == ["PreToolUse"], sorted(hooks)
        assert len(hooks["PreToolUse"]) == 1 and hooks["PreToolUse"][0]["matcher"] == MATCH, hooks
        cmds = [h["command"] for h in hooks["PreToolUse"][0]["hooks"]]
        assert cmds == ['python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/dupes_guard.py"'], cmds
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
        # a name graphify's graph holds: a function inside a function is no name of the file
        import importlib.util
        spec = importlib.util.spec_from_file_location("guard_in_test", repo / ".claude" / "hooks" / "dupes_guard.py")
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)
        (repo / "one.py").write_text("def outer_one():\n    def inner_one():\n        pass\n", encoding="utf-8")
        (repo / "graphify-out").mkdir()
        (repo / "graphify-out" / "graph.json").write_text(json.dumps({"nodes": [
            {"label": f"{name}()", "file_type": "code", "source_file": "one.py"} for name in ("outer_one", "inner_one")]}), encoding="utf-8")
        guard.ROOT = repo
        found = guard.index()
        assert "outer_one" in found and "inner_one" not in found, dict(found)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("dupes.graph installed")
