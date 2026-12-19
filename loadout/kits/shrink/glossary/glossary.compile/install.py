"""A short code for each long string this repo's tool outputs keep repeating, told once at the start, used after.

    python <GithubMaster>/loadout/kits/shrink/glossary/glossary.compile/install.py <repo>
    python install.py --selftest

Copies glossary.py and compact.drop's compact_drop.py (its tool-result reader) to .claude/hooks/ and adds it as a
SessionStart hook (each start: the glossary told, and at a first start compiled again from the repo's transcripts
into .claude/glossary.md) and a PostToolUse hook on Bash and PowerShell (each long string in the output given its
code). It changes what the session reads, never what runs; a file's text (cat, git diff...) is never coded. One hook
process after every shell call; no tokens unless it acts, and then fewer. Stacks on anything: trim.pointer,
trim.novel and trim.paths included (trim.paths makes paths relative, and a relative path is short, so fewer get a
code). Safe to run again. """

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/glossary.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "glossary.py")
    settings_merge.place(HERE.parents[2] / "remember" / "compact" / "compact.drop", repo, "compact_drop.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "SessionStart": [{"hooks": hook}],
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": hook}],
    })


def selftest() -> int:
    import json
    import tempfile
    scripts = [(HERE, "glossary.py"),
               (HERE.parents[2] / "remember" / "compact" / "compact.drop", "compact_drop.py")]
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
            assert {k: len(v) for k, v in hooks.items()} == {"SessionStart": 1, "PostToolUse": 1}, hooks
            assert all("glossary.py" in h["command"] for v in hooks.values() for g in v for h in g["hooks"]), hooks
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("glossary.compile installed")
