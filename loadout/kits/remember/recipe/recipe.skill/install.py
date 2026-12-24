"""recipe.skill: drafts a skill from the process a session just followed, from its transcript.

Why: Max's notes of 2026-12-02 (the shipping video): "anytime you've created a process you're happy with, turn it
into a skill, so you're not starting from scratch every single time" (there: /launch-site, any product to a live
site). A session asked to do that writes from memory, after compactions; recipe.bash keeps the shell commands, not
the asks. This drafts from the transcript itself, to docs/skill-drafts/, with the checklist that makes it general.
What it adds: recipe_skill.py and hookkit.py in .claude/hooks/; docs/skill-drafts/ allowed as new. No hook.
Cost every session: 0 bytes at start, no hooks. Measured: not measured.

    python -B install.py <repo>          copies recipe_skill.py and hookkit.py to .claude/hooks/
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "recipe_skill.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.allow_new(repo, ["docs/skill-drafts/*"], "recipe.skill")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recipe.skill installed")
