"""Install the grade.proof script (grade_proof.py): fires known-wrong and honest answers at a grader and lists every
wrong one it passes (GAP) and honest one it refuses (MISS).

    python <GithubMaster>/loadout/checks/grade/grade.proof/install.py <repo>

Copies grade_proof.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B grade_proof.py --selftest`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "grade_proof.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("grade.proof installed")
