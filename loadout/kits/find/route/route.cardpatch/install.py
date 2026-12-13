"""route.cardpatch: A helper returns a patch to the card index; a script applies it after checking the paths it names exist.

Card 044, bred child `calper` (prior art: PatchBoard). Why: a helper's prose dies with its session; a patch to the
index outlives it. A patch naming a file that does not exist is refused whole. Core only: the index is
.claude/state/card-index.json, not the fractal card database. Cost every session: 0 at start, no hook.
Measured: not measured.

    python <GithubMaster>/loadout/kits/find/route/route.cardpatch/install.py <repo>      copies cardpatch.py to .claude/hooks/cardpatch.py; safe to run again
    python -B cardpatch.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "cardpatch.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.cardpatch installed")
