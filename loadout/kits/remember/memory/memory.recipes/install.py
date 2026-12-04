"""Workflow memory: a task solved here leaves its recipe (files, commands, the test that passed); a like prompt later
is handed it, so the session goes to the files instead of searching for them.

    python <GithubMaster>/loadout/kits/remember/memory/memory.recipes/install.py <repo>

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


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.recipes installed")
