"""Make sure the owner knows: they are shown every refusal before their next message, and asked before a new package.

    python <GithubMaster>/loadout/guards/rebuild/rebuild.notice/install.py <repo>
    python install.py --selftest

A guard that refuses tells the session, not Max. This piece adds the two hooks that tell him
(rebuild_notice.py's docstring): his next message is held once while anything he has not seen was
refused, and the first file of a new package under src/ stops and asks him, naming the packages the repo
already has. It refuses nothing itself. It reads the ledger dupes.graph and gate.base write, so with
neither installed it has nothing to show and only asks about new packages. Stacks on anything. Safe to
run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rebuild_notice.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "rebuild_notice.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "rebuild_notice.py", dest)
    settings_merge.merge(repo, {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK + " --prompt"}]}],
        "PreToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": HOOK}]}],
    })


def selftest() -> int:
    import json
    import tempfile
    want = ['.claude/hooks/rebuild_notice.py', '.claude/settings.json']
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        def tree() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
        before = set(tree())
        install(repo)
        made = tree()
        assert sorted(set(made) - before) == sorted(set(want) - before), sorted(made)
        assert (repo / ".claude" / "hooks" / 'rebuild_notice.py').read_text(encoding="utf-8") == (HERE / 'rebuild_notice.py').read_text(encoding="utf-8")
        hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        assert 'rebuild_notice.py' in json.dumps(hooks), hooks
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
    print("rebuild.notice installed")
