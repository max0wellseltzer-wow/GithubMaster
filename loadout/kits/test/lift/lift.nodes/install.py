"""lift.nodes: turns softgap lines into gap | test | falsifier nodes, UNTESTED where no test matches (card 296; bred from lift.softgap x drill-gap-falsifier-queue).

    python -B install.py <repo>          copies nodes.py to .claude/hooks/ as a tool (no hook is wired)

The script's own selftest is the proof: python -B nodes.py --selftest. Cost every session: 0 at start; a walk of the
test files on demand. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "nodes.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.nodes installed")
