"""lift.stale: at session start, names the passing claims whose file changed since the claim pinned it (card 291; bred from claims.tests x ack-hash-falsifier-count).

    python -B install.py <repo>          copies lift_stale.py and hookkit.py to .claude/hooks/, wires SessionStart:startup

The script's own selftest is the proof: python -B lift_stale.py --selftest. Cost every session: one hook run at start;
one line per stale claim. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_stale.py", {"SessionStart": "startup"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.stale installed")
