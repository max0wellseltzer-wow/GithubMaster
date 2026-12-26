"""Records each shell command that succeeded, per session, so the owner can replay what a session did as a script.

    python <GithubMaster>/loadout/kits/remember/recipe/recipe.bash/install.py <repo>
    python install.py --selftest

PostToolUse on Bash, Edit and Write records; a UserPromptSubmit hook names the tool when a script of the session is asked for. Tool: recipe_bash.py [session_id|last] prints the script. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "recipe_bash.py", {"PostToolUse": "Bash|Edit|Write", "UserPromptSubmit": ""}, "--hook")


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'recipe_bash.py']
        assert (hooks / 'recipe_bash.py').read_bytes() == (HERE / 'recipe_bash.py').read_bytes()
        settings = (repo / ".claude" / "settings.json").read_text()
        wired = json.loads(settings)["hooks"]
        assert sorted(wired) == ['PostToolUse', 'UserPromptSubmit'], sorted(wired)
        for event, groups in wired.items():
            cmds = [h["command"] for g in groups for h in g["hooks"]]
            assert len([c for c in cmds if 'recipe_bash.py' in c]) == 1, (event, cmds)
        install(repo)                                          # again: same files, same settings, no second hook
        assert (repo / ".claude" / "settings.json").read_text() == settings
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'recipe_bash.py']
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
    print("recipe.bash installed")
