"""claims.witness: "I fixed src/a.py" is sent back when the file holds the same bytes as when the turn began (claims_witness.py).

    python <GithubMaster>/loadout/checks/claims/claims.witness/install.py <repo>

Beside claims.deeds, whose claim reading it uses. UserPromptSubmit notes the changed files' hashes, Stop compares.
Copies claims_witness.py, claims.deeds/claims_deeds.py and kits/hookkit.py to .claude/hooks/. Safe to run again.
Cost every session: no bytes at start, one process a prompt and one a stop. Measured on scripted scenes only.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "claims.deeds", repo, "claims_deeds.py")
    settings_merge.kit(HERE, repo, "claims_witness.py", {"UserPromptSubmit": "", "Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.witness installed")
