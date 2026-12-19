"""Install the nap.outside hook (nap_outside.py): names up to five files that changed while the session idled.

    python <GithubMaster>/loadout/checks/nap/nap.outside/install.py <repo>

Copies nap_outside.py and hookkit.py to <repo>/.claude/hooks/ and wires it to Stop and UserPromptSubmit. Never blocks the session.
Its selftest is the proof: python -S -B nap_outside.py --selftest. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "nap_outside.py", {'Stop': '', 'UserPromptSubmit': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("nap.outside installed")
