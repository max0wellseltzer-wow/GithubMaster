"""cache.depth: saves each start's source dump so the first differing byte and kept share can be read.

    python <GithubMaster>/loadout/kits/limit/cache/cache.depth/install.py <repo>

Copies cache_depth.py, cache_blame.py (imported by it) and kits/hookkit.py to .claude/hooks/ and wires one silent
SessionStart hook. Cost every session: 0 tokens, one hook run at start, two small files in scratch/cache/.
Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "cache.blame", repo, "cache_blame.py")
    settings_merge.kit(HERE, repo, "cache_depth.py", {"SessionStart": ""}, "--hook")
    settings_merge.ignore(repo, ["scratch/cache/"], "cache.blame, cache.depth, cache.proof: what each start held, this machine's only")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.depth installed")
