"""guide.yes: a yes the owner gives without reading cannot lower quality.

Why: Max, 2026-12-05: "I like to do dumbstuff like not read the things I say yes or no to. Make githubmaster foolproof
for creating quality even dealing with a user like that." A bare yes is narrowed to the last undoable step, a plan
must carry `Verify:` and `Undo:` lines, and a question's first option must be the recommended, undoable one (all in
guide_yes.py's docstring). It also sets GHM_CUT_SECOND=refuse, so cut.ask (if installed) never hands a big cut or a
weaker test to a permission click; only a typed `cut: ok` line lets one through.
Cost every session: 0 bytes at start; one hook run per prompt and per ExitPlanMode or AskUserQuestion call; ~480 bytes
of context on a bare-yes prompt only.
Measured: not measured.
The hook itself is guide_yes.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies guide_yes.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guide_yes.py", {"UserPromptSubmit": "", "PreToolUse": "ExitPlanMode|AskUserQuestion"},
                       "--hook")
    settings_merge.env(repo, {"GHM_CUT_SECOND": "refuse"})
    settings_merge.ignore(repo, [".claude/hooks/__pycache__/"], "guide.yes")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guide.yes installed")
