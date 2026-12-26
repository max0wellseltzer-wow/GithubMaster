"""firstlook.refs: lists a references folder with sizes and shapes so design starts from it.

Why: Max's notes of 2026-12-02 (the shipping video): "the way Claude works the best is by finding beautiful visual
references": save five screenshots in references/, then have a helper study them for a design system. A session
that is not told the folder exists designs from its defaults. This names the references when the owner asks for
something that is looked at (a page, a layout, a logo), so the first design read is the references, not a guess.
What it adds: firstlook_refs.py and hookkit.py in .claude/hooks/; a UserPromptSubmit hook.
Cost every session: 0 bytes, but one line (~300 bytes) once, when such a prompt meets a references/ with files.
Measured: not measured.

    python -B install.py <repo>          copies the tool and hookkit.py to .claude/hooks/, wires the prompt hook
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "firstlook_refs.py", {"UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("firstlook.refs installed")
