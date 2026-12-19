"""Shell output full of color codes and progress-bar rewrites reaches the session without them.

    python <GithubMaster>/loadout/kits/shrink/ansi/ansi.strip/install.py <repo>
    python install.py --selftest

Copies ansi_strip.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook for Bash and
PowerShell. Silent on small or clean output. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "ansi_strip.py", {"PostToolUse": "Bash|PowerShell"})


def selftest() -> int:
    import json
    import tempfile
    scripts = [(HERE, "ansi_strip.py"),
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
            assert all("ansi_strip.py" in h["command"] for v in hooks.values() for g in v for h in g["hooks"]), hooks
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ansi.strip installed")
