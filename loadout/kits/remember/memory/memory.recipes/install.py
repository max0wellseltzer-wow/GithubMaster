"""Workflow memory: a task solved here leaves its recipe (files, commands, the test that passed); a like prompt later
is handed it, so the session goes to the files instead of searching for them.

    python <GithubMaster>/loadout/kits/remember/memory/memory.recipes/install.py <repo>
    python install.py --selftest

Copies recipes.py to .claude/hooks/ and adds it as a Stop hook (writes a recipe when edits were made and the last
test passed) and a UserPromptSubmit hook (gives the closest recipe when a prompt's words overlap one by a third or
more; under 900 bytes, and only then). Recipes live in the git folder, never in the tree. Needs git. Stacks on
anything, memory.base included (that holds notes a person writes; this holds routes code records). Its selftest runs
first and a failing hook is not installed. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402
import recipes  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/recipes.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    if recipes.selftest():                                   # a hook that fails its own test is never installed
        raise SystemExit("memory.recipes: its selftest failed; nothing installed")
    dest = repo / ".claude" / "hooks" / "recipes.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "recipes.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its shell-write reader
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"Stop": [{"hooks": hook}], "UserPromptSubmit": [{"hooks": hook}]})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'recipes.py']
        assert (hooks / 'recipes.py').read_bytes() == (HERE / 'recipes.py').read_bytes()
        settings = (repo / ".claude" / "settings.json").read_text()
        wired = json.loads(settings)["hooks"]
        assert sorted(wired) == ['Stop', 'UserPromptSubmit'], sorted(wired)
        for event, groups in wired.items():
            cmds = [h["command"] for g in groups for h in g["hooks"]]
            assert len([c for c in cmds if 'recipes.py' in c]) == 1, (event, cmds)
        install(repo)                                          # again: same files, same settings, no second hook
        assert (repo / ".claude" / "settings.json").read_text() == settings
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'recipes.py']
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
    print("memory.recipes installed")
