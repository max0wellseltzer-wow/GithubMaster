"""Asked before: a session whose first prompt an earlier session here already answered is handed that answer.

    python <GithubMaster>/loadout/kits/find/recall/recall.again/install.py <repo>
    python install.py --selftest

Copies again.py, budget.price's price_tag.py (the prompt matching it imports), budget.window's usage_window.py (which
price_tag.py imports), scrub.py (which cuts private text and secrets from what is quoted) and what scrub.py needs,
secrets.write's secrets_write.py and kits/hookkit.py, to .claude/hooks/, and adds one UserPromptSubmit hook. Only
again.py is hooked: the others are copied as code, and add no hook of their own. It speaks at most once a session, only
when an earlier session's first prompt shares most of its words. Stacks on anything, budget.price included (the same
files, copied once). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/again.py"'
BUDGET = LOADOUT / "kits" / "limit" / "budget"


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "again.py")
    settings_merge.place(BUDGET / "budget.price", repo, "price_tag.py")
    settings_merge.place(BUDGET / "budget.window", repo, "usage_window.py")
    settings_merge.place(HERE, repo, "scrub.py")
    settings_merge.place(LOADOUT / "guards" / "secrets" / "secrets.write", repo, "secrets_write.py")
    settings_merge.place(LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.merge(Path(repo).resolve(), {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


def selftest() -> int:
    import json
    import tempfile

    kits = settings_merge.LOADOUT / "kits"
    expect = ['again.py', 'hookkit.py', 'price_tag.py', 'scrub.py', 'secrets_write.py', 'usage_window.py']
    events = {'UserPromptSubmit': 'again.py'}
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(x.name for x in hooks.iterdir()) == sorted(expect), sorted(x.name for x in hooks.iterdir())
        for name in expect:                      # each copy is the piece's own file, byte for byte
            src = (kits if name == "hookkit.py" else HERE if (HERE / name).is_file() else next(LOADOUT.rglob(name)).parent) / name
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
    print("recall.again installed")
