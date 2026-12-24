"""claims.flow: a reply that calls a workflow run done when the runner says otherwise is sent back once (claims_flow.py).

    python <GithubMaster>/loadout/checks/claims/claims.flow/install.py <repo>

Why: a gate in the runner cannot stop a reply from calling a stopped run done; this reads the run and the reply side by side.
Cost every session: 0 bytes at start; one Stop run, silent unless the reply claims what the run's record denies.
Measured: not measured (its selftest is the proof that it speaks and stays silent where it should).
Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_flow.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.flow installed")
