"""Keeps the last 30 prompts, and after /clear or a compact reminds the session of the last three.

    python <GithubMaster>/loadout/kits/remember/prompts/prompts.log/install.py <repo>
    python install.py --selftest

UserPromptSubmit logs; SessionStart (clear, compact) shows three. Tool: prompts_log.py [N]. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "prompts_log.py", {"UserPromptSubmit": "", "SessionStart": "clear|compact"}, "--hook")


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'prompts_log.py']
        assert (hooks / 'prompts_log.py').read_bytes() == (HERE / 'prompts_log.py').read_bytes()
        settings = (repo / ".claude" / "settings.json").read_text()
        wired = json.loads(settings)["hooks"]
        assert sorted(wired) == ['SessionStart', 'UserPromptSubmit'], sorted(wired)
        for event, groups in wired.items():
            cmds = [h["command"] for g in groups for h in g["hooks"]]
            assert len([c for c in cmds if 'prompts_log.py' in c]) == 1, (event, cmds)
        install(repo)                                          # again: same files, same settings, no second hook
        assert (repo / ".claude" / "settings.json").read_text() == settings
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'prompts_log.py']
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
    print("prompts.log installed")
