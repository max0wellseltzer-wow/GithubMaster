"""A file read again, unchanged, in the same context: one line instead of the whole file.

    python <GithubMaster>/loadout/kits/find/reads/reads.once/install.py <repo>
    python install.py --selftest

Copies read_once.py to .claude/hooks/ and adds it as a PostToolUse hook on Read and as a SessionStart and
PreCompact hook (a compaction or /clear makes it forget, because the earlier copy is gone). It changes what the
session reads, never what runs. One hook process after every Read; no tokens unless it acts, and then fewer.
Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/read_once.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "read_once.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "read_once.py", dest)
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {
        "PostToolUse": [{"matcher": "Read", "hooks": hook}],
        "SessionStart": [{"matcher": "compact|clear", "hooks": hook}],
        "PreCompact": [{"hooks": hook}],
    })


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        dest = repo / ".claude" / "hooks" / "read_once.py"
        assert dest.read_bytes() == (HERE / "read_once.py").read_bytes()
        settings = repo / ".claude" / "settings.json"
        text = settings.read_text(encoding="utf-8")
        groups = json.loads(text)["hooks"]["PreCompact"]
        assert [g["hooks"][0]["command"] for g in groups] == [HOOK]
        install(repo)                                    # twice is safe: nothing added again
        assert settings.read_text(encoding="utf-8") == text
        assert dest.read_bytes() == (HERE / "read_once.py").read_bytes()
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
    print("reads.once installed")
