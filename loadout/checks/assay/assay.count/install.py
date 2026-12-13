"""Install the assay.count hook (assay_count.py): warns for a test function that has no assert.

    python <GithubMaster>/loadout/checks/assay/assay.count/install.py <repo>

Copies assay_count.py and hookkit.py to <repo>/.claude/hooks/ and wires it to PostToolUse (Edit|Write). Never blocks the session.
Its selftest is the proof: python -S -B assay_count.py --selftest. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "assay_count.py", {'PostToolUse': 'Edit|Write'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("assay.count installed")
