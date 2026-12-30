"""Negative space: what sessions searched for here and did not find, told to the next one at its start.

    python <GithubMaster>/loadout/kits/find/recall/recall.absent/install.py <repo>
    python install.py --selftest

Copies absent.py to .claude/hooks/ and adds it as a PostToolUse hook on Glob and Grep, a PostToolUseFailure hook on
Read and a SessionStart hook. It keeps .claude/absent.jsonl in the repo, out of git's sight. Cost every session: at most 12 lines at
start, none when nothing was missed. Stacks on anything, recall.ledger included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/absent.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "absent.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Glob|Grep", "hooks": hook}],
        "PostToolUseFailure": [{"matcher": "Read", "hooks": hook}],
        "SessionStart": [{"hooks": hook}],
    })


def selftest() -> int:
    import json
    import tempfile

    kits = settings_merge.LOADOUT / "kits"
    expect = ['absent.py']
    events = {'PostToolUse': 'absent.py', 'PostToolUseFailure': 'absent.py', 'SessionStart': 'absent.py'}
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(x.name for x in hooks.iterdir()) == sorted(expect), sorted(x.name for x in hooks.iterdir())
        for name in expect:                      # each copy is the piece's own file, byte for byte
            src = (kits if name == "hookkit.py" else HERE if (HERE / name).is_file() else next(kits.rglob(name)).parent) / name
            assert (hooks / name).read_bytes() == src.read_bytes(), name
        settings = repo / ".claude" / "settings.json"
        if events:
            conf = json.loads(settings.read_text(encoding="utf-8"))["hooks"]
            assert set(conf) == set(events), set(conf)
            for event, script in events.items():
                cmds = [h["command"] for g in conf[event] for h in g["hooks"]]
                assert any(c.endswith("/.claude/hooks/" + script + '"') or script in c for c in cmds), (event, cmds)
        else:
            assert not settings.exists()         # this piece wires nothing
        before = sorted(x.relative_to(repo).as_posix() for x in repo.rglob("*"))
        text = settings.read_text(encoding="utf-8") if events else ""
        install(repo)                            # again: same files, same settings, no second hook
        assert sorted(x.relative_to(repo).as_posix() for x in repo.rglob("*")) == before
        assert (settings.read_text(encoding="utf-8") if events else "") == text
        ghost = repo / "no-such-folder"
        try:
            install(ghost)
            raise AssertionError("a path that is no folder was not refused")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        assert not ghost.exists()
        assert sorted(x.relative_to(repo).as_posix() for x in repo.rglob("*")) == before
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.absent installed")
