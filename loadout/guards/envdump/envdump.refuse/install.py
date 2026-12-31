"""Install the env-dump guard (envdump_refuse.py): a shell command that would print secrets is refused.

    python <GithubMaster>/loadout/guards/envdump/envdump.refuse/install.py <repo>
    python install.py --selftest

Copies envdump_refuse.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on the shell tools, Read and Grep (a private key or .env read whole). One
process per shell command; no tokens unless it refuses. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "envdump_refuse.py", {"PreToolUse": "Bash|PowerShell|Monitor|Read|Grep"})


def selftest() -> int:
    import json
    import tempfile
    want = ['.claude/hooks/envdump_refuse.py', '.claude/hooks/hookkit.py', '.claude/settings.json']
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        def tree() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
        before = set(tree())
        install(repo)
        made = tree()
        assert sorted(set(made) - before) == sorted(set(want) - before), sorted(made)
        assert (repo / ".claude" / "hooks" / 'envdump_refuse.py').read_text(encoding="utf-8") == (HERE / 'envdump_refuse.py').read_text(encoding="utf-8")
        hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        assert 'envdump_refuse.py' in json.dumps(hooks), hooks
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
    print("envdump.refuse installed")
