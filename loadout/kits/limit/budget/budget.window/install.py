"""Tell a session, once, when this PC's five-hour usage window is near its own largest, and when it resets.

    python <GithubMaster>/loadout/kits/limit/budget/budget.window/install.py <repo>
    python install.py --selftest

Copies usage_window.py to .claude/hooks/ and adds one UserPromptSubmit hook. It reads every transcript on this PC of
the last week (only the changed ones again) and says nothing until the window now passes 80% of the week's largest;
then one line, once a window. `python .claude/hooks/usage_window.py now` prints the week's windows.
Stacks on anything, budget.meter and budget.cap included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/usage_window.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "usage_window.py")
    settings_merge.merge(Path(repo).resolve(), {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


def selftest() -> int:
    import json
    import tempfile

    kits = settings_merge.LOADOUT / "kits"
    expect = ['usage_window.py']
    events = {'UserPromptSubmit': 'usage_window.py'}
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
    print("budget.window installed")
