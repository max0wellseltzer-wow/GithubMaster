"""A prompt 'decide: <text>' appends a dated line to docs/decisions.md; new sessions are shown the last five.

    python <GithubMaster>/loadout/kits/remember/decide/decide.log/install.py <repo>

UserPromptSubmit writes the line; SessionStart (startup, clear) shows five. Registers docs/decisions.md as an allowed new file. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "decide_log.py", {"UserPromptSubmit": "", "SessionStart": "startup|clear"}, "--hook")
    settings_merge.allow_new(repo, ["docs/decisions.md"], "decide.log")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("decide.log installed")
