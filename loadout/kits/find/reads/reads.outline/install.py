"""A whole read of a big file (over 400 lines) is answered with its outline and line ranges; reads with an offset
or limit pass.

    python <GithubMaster>/loadout/kits/find/reads/reads.outline/install.py <repo>
    python install.py --selftest

Copies read_outline.py to .claude/hooks/ and adds it as a PreToolUse hook on Read. It refuses one call and gives the
outline in the refusal, so it costs a turn when it acts: the bench's leave-one-out arm says whether the lines not
read pay for that turn. Stacks on anything, reads.once included. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/read_outline.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "read_outline.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "read_outline.py", dest)
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Read", "hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        dest = repo / ".claude" / "hooks" / "read_outline.py"
        assert dest.read_bytes() == (HERE / "read_outline.py").read_bytes()
        settings = repo / ".claude" / "settings.json"
        text = settings.read_text(encoding="utf-8")
        groups = json.loads(text)["hooks"]["PreToolUse"]
        assert [g["hooks"][0]["command"] for g in groups] == [HOOK]
        install(repo)                                    # twice is safe: nothing added again
        assert settings.read_text(encoding="utf-8") == text
        assert dest.read_bytes() == (HERE / "read_outline.py").read_bytes()
    with tempfile.TemporaryDirectory() as t:
        ghost = Path(t) / "ghost-dir"
        try:
            install(ghost)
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
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.outline installed")
