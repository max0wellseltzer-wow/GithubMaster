"""A resume starts from one command: the last commit, the next three moves and one command that takes the fix.

    python <GithubMaster>/loadout/kits/remember/packet/packet.fix/install.py <repo>

Card 054. Rests on far parent reckonit (left over: no state summary at all). Why: a resume from a summary re-reads;
from a fixed position it acts. A prompt 'next: a; b; c' and 'fix: <command>' are kept in the git folder; SessionStart
shows about ten lines, silent if none kept. Core only: no tests-pass flag, nothing guessed from the transcript. Cost every
session: one hook run per prompt; about ten lines at a resume. Dies if session 2 costs more than with a summary.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "packet_fix.py", {'UserPromptSubmit': '', 'SessionStart': 'startup|clear|resume'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.fix installed")
