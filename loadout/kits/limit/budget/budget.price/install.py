"""A price tag on a task before it starts: what like tasks cost this repo's sessions before, when that was a lot.

    python <GithubMaster>/loadout/kits/limit/budget/budget.price/install.py <repo>
    python install.py --selftest

Copies price_tag.py and budget.window's usage_window.py (the transcript reader it uses) to .claude/hooks/ and adds one
UserPromptSubmit hook. It speaks at most once a session, only when three or more earlier sessions began alike and
their median cost passed GHM_PRICE_TAG (default 3M input-token equivalents). Stacks on anything, budget.window
included (the same usage_window.py, copied once). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/price_tag.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "price_tag.py")
    settings_merge.place(HERE.parent / "budget.window", repo, "usage_window.py")
    settings_merge.merge(Path(repo).resolve(), {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


def selftest() -> int:
    import json
    import tempfile

    kits = settings_merge.LOADOUT / "kits"
    expect = ['price_tag.py', 'usage_window.py']
    events = {'UserPromptSubmit': 'price_tag.py'}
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
    print("budget.price installed")
