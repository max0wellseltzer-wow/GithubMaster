"""lift.snapshot: saves which tests pass and shows what stopped passing since (card 295; bred from lift.marks x falsifier-view).

    python -B install.py <repo>          copies snap.py and hookkit.py to .claude/hooks/ as a tool (no hook is wired)

The script's own selftest is the proof: python -B snap.py --selftest. Cost every session: 0 at start; one pytest run
per save or diff. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "snap.py")
    settings_merge.place(HERE.parents[2] / "kits", Path(repo), "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.snapshot installed")
