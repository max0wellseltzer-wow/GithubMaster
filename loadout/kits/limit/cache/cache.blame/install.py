"""cache.blame: names the start source and lines that changed since the last start.

    python <GithubMaster>/loadout/kits/limit/cache/cache.blame/install.py <repo>

Copies cache_blame.py and kits/hookkit.py to .claude/hooks/ and wires one SessionStart hook. It prints nothing;
each start it appends a line diff to scratch/cache/blame.txt and stores old bytes under scratch/cache/blobs/.
Cost every session: 0 tokens, one hook run at start, disk only. Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "cache_blame.py", {'SessionStart': ''}, "--hook")
    settings_merge.ignore(repo, ["scratch/cache/"], "cache.blame, cache.depth, cache.proof: what each start held, this machine's only")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.blame installed")
