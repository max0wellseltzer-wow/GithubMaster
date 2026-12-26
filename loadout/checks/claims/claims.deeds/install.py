"""Install the deed check (claims_deeds.py): "I pushed it", "I committed it" and "I fixed src/a.py" are not said while git and
the session's own calls show otherwise.

    python <GithubMaster>/loadout/checks/claims/claims.deeds/install.py <repo>

Third of a family: claims.tests checks "tests pass", claims.files checks "I created `x`". Copies claims_deeds.py and
kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. Git's state decides, the calls only excuse.
Cost every session: no bytes at start, one process a stop, tokens only when it sends back, and then once.
Measured: acted scenes only; no real session was at hand to replay. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_deeds.py", {"Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.deeds installed")
