"""Install the acupuncturist at session start: a new session hears where the last one leaked usage, and the needle.

    python <GithubMaster>/loadout/checks/acupuncture/acupuncture.base/install.py <repo>

One SessionStart hook that runs loadout/acupunctureGHM.py --start on the workspace. It reads the last session's
transcript against the workspace's own norm (the median of the sessions before it) and names at most three points
that ran at twice the norm or more, each with the piece that closes it; it prints nothing when the pulse is even,
on a resume and after a compaction, so it costs a session no context then. It never blocks a session from starting.
The doctor (doctor.base) says whether the pieces work; this says where the sessions spend. Stacks on anything.
Nothing is copied into the workspace: the hook runs the tool where GithubMaster keeps it (settings_merge.start_hook).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.start_hook(Path(repo).resolve(), G / "acupunctureGHM.py")


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("acupuncture.base installed")
