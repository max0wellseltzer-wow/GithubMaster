"""lift.delta: every new piece's installer names its nearest piece and the delta, and the piece exists (GithubMaster only).

    python -B install.py <repo>          adds delta_check.py to .claude/hooks/ and one line to the check list (gate.base)
    python -B install.py --selftest      delta_check.py's own selftest

Card 069 (test/lift; Controlled Fire's nearest-neighbour delta; the README's "No second copy, no rebuild"). Nearest
neighbour: the dupes and island checks of checkupGHM.py, which refuse a copied body or a piece nothing names, after the fact;
this one asks, before the piece is committed, for one line, `nearest: <piece>; delta: <one sentence>`, and refuses a
named piece that is not there. `nearest: none (<reason>)` passes, so a piece that is rightly new is never blocked.
Installed through gate.base, as lift.changed is: it runs when a session ends, and before a commit if gate.base --commits
is installed. Reads git's status for added or untracked install.py files; old installers are not judged. Cost every
session: 0 at start; a check line at the end (one git status and a walk of the tree). Measured: not measured; the card's
kill test, that the dupes and island checks already stop every rebuild this would, has not been run.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

GATE = G / "checks" / "gate" / "gate.base" / "install.py"


def install(repo: Path) -> None:
    settings_merge.piece(GATE).add(settings_merge.repo_folder(Path(repo)).resolve(), HERE / "delta_check.py", "lift.delta")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "delta_check.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.delta installed")
