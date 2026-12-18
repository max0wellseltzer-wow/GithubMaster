"""Install the owner's to-do (owner_todo.py): what a session asks the owner to do ("👉 YOU: ...") is kept and shown again.

    python <GithubMaster>/loadout/kits/remember/owner/owner.todo/install.py <repo>
    python install.py --selftest

Copies owner_todo.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop, UserPromptSubmit and SessionStart
hook. Stop reads the session's last reply (the transcript's last 512 KB at most); the other two say something only
when items are open, or when the owner asks ("what do I do", "my todo") or ticks one off ("done 2"). Stacks on
anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "owner_todo.py", {"Stop": "", "UserPromptSubmit": "", "SessionStart": "startup|clear|resume"})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'owner_todo.py']
        assert (hooks / 'owner_todo.py').read_bytes() == (HERE / 'owner_todo.py').read_bytes()
        settings = (repo / ".claude" / "settings.json").read_text()
        wired = json.loads(settings)["hooks"]
        assert sorted(wired) == ['SessionStart', 'Stop', 'UserPromptSubmit'], sorted(wired)
        for event, groups in wired.items():
            cmds = [h["command"] for g in groups for h in g["hooks"]]
            assert len([c for c in cmds if 'owner_todo.py' in c]) == 1, (event, cmds)
        install(repo)                                          # again: same files, same settings, no second hook
        assert (repo / ".claude" / "settings.json").read_text() == settings
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'owner_todo.py']
        ghost = repo / "ghost"                                 # no folder: refused, nothing made
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was accepted")
        assert not ghost.exists() and sorted(p.name for p in repo.iterdir()) == [".claude"]
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("owner.todo installed")
