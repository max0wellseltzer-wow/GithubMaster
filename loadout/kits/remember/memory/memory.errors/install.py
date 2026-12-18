"""The error atlas: an error this repo's sessions already fixed comes back with what fixed it.

    python <GithubMaster>/loadout/kits/remember/memory/memory.errors/install.py <repo>
    python install.py --selftest

Copies error_atlas.py to .claude/hooks/ and adds it as a PostToolUse and PostToolUseFailure hook on the shell and
file-editing tools. It learns into .claude/error-atlas.jsonl (commit it to share it with every clone). One hook
process after every shell call and edit; no tokens until a known error comes back, then a few lines.
Stacks on anything, breaker.trip and memory.recipes included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/error_atlas.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "error_atlas.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell|Edit|Write|MultiEdit", "hooks": hook}],
        "PostToolUseFailure": [{"matcher": "Bash|PowerShell", "hooks": hook}],
    })



def selftest() -> int:
    import json
    import runpy
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['error_atlas.py'], list(hooks.iterdir())
        assert (hooks / "error_atlas.py").read_bytes() == (HERE / "error_atlas.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PostToolUse', 'PostToolUseFailure'], cfg["hooks"]
        assert all("error_atlas.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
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
    print("memory.errors installed")
