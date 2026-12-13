"""route.pool: One helper per top folder in parallel; a script merges the cards and prints the summed cost.

Card 046, resting on F4; the trap of two benches at once (ticket 18) shapes the test: one bench at a time. Why: a
lead reading a big repo serially pays for it in wall time and context. Core only: it starts the helpers and merges.
Cost every session: 0 at start; N helpers a run.
Measured: not measured (it dies if it costs more than one helper for the same answers).

    python <GithubMaster>/loadout/kits/find/route/route.pool/install.py <repo>      copies pool.py to .claude/hooks/pool.py; safe to run again
    python -B pool.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "pool.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.pool installed")
