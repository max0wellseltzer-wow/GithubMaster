"""A Python traceback reaches the session with its own frames whole and the library frames counted.

    python <GithubMaster>/loadout/kits/shrink/trace/trace.frames/install.py <repo>
    python install.py --selftest

Copies trace_frames.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook for Bash and
PowerShell. Silent unless the cut saves 1,000 bytes or more. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trace_frames.py", {"PostToolUse": "Bash|PowerShell"})


def selftest() -> int:
    import json
    import tempfile
    scripts = [(HERE, "trace_frames.py"),
               (Path(settings_merge.__file__).resolve().parent / "kits", "hookkit.py")]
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
            assert all("trace_frames.py" in h["command"] for v in hooks.values() for g in v for h in g["hooks"]), hooks
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trace.frames installed")
