"""Lines no one reads (minified code, base64, hex, one-line JSON) reach the session as tags and one path.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.blob/install.py <repo>
    python install.py --selftest

Copies trim_blob.py to .claude/hooks/ and adds one PostToolUse hook on Bash and PowerShell. It changes what the
session reads, never what runs. The whole outputs pile up in scratch/blob/ (scratch/ is ignored by git here): the
sweep, or Max, clears them. One hook process after every shell call; no tokens unless it acts, and then fewer.
Stacks on anything, trim.pointer included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_blob.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "trim_blob.py")
    settings_merge.ignore(repo, ["scratch/"], "kits/shrink/trim/trim.blob")
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}],
    })


def selftest() -> int:
    import json
    import tempfile
    scripts = [(HERE, "trim_blob.py")]
    names = sorted(n for _, n in scripts)
    with tempfile.TemporaryDirectory() as t:
        ghost = Path(t) / "ghost"
        try:
            install(ghost)
            raise AssertionError("a path that is no folder was not refused")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        assert not ghost.exists() and not any(Path(t).iterdir()), "a refused install made something"
        repo = Path(t) / "repo"
        repo.mkdir()
        for _ in range(2):                                   # the second run must change nothing
            install(repo)
            claude = repo / ".claude"
            assert sorted(p.name for p in (claude / "hooks").iterdir()) == names, list((claude / "hooks").iterdir())
            for src, n in scripts:
                assert (claude / "hooks" / n).read_bytes() == (src / n).read_bytes(), n
            hooks = json.loads((claude / "settings.json").read_text(encoding="utf-8"))["hooks"]
            assert {k: len(v) for k, v in hooks.items()} == {"PostToolUse": 1}, hooks
            assert all("trim_blob.py" in h["command"] for v in hooks.values() for g in v for h in g["hooks"]), hooks
            assert "scratch/" in (repo / ".gitignore").read_text(encoding="utf-8"), "scratch/ not ignored"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.blob installed")
