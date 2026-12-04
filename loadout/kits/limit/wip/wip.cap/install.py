"""Install the work-in-progress cap (wip_cap.py): too many uncommitted files, no new file is touched.

    python <GithubMaster>/loadout/kits/limit/wip/wip.cap/install.py <repo>

Copies wip_cap.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on Write, Edit and
MultiEdit. One git status per edit; no tokens unless it refuses. GHM_WIP in the environment sets the cap (12).
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "wip_cap.py", {"PreToolUse": "Write|Edit|MultiEdit"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("wip.cap installed")
