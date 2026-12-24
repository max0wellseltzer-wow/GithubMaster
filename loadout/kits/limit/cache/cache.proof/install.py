"""cache.proof: logs a sha per start chunk and the cache-read figure, so a cache miss can be tied to a chunk.

    python <GithubMaster>/loadout/kits/limit/cache/cache.proof/install.py <repo>

Copies cache_proof.py, cache_blame.py (imported by it) and kits/hookkit.py to .claude/hooks/ and wires a silent
SessionStart hook and a silent Stop hook. Cost every session: 0 tokens, two hook runs, a few rows in scratch/cache/proof.tsv.
Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "cache.blame", repo, "cache_blame.py")
    settings_merge.kit(HERE, repo, "cache_proof.py", {"SessionStart": "", "Stop": ""}, "--hook")
    settings_merge.ignore(repo, ["scratch/cache/"], "cache.blame, cache.depth, cache.proof: what each start held, this machine's only")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.proof installed")
