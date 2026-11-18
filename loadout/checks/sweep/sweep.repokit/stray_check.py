"""Check: no new file sits outside the layout this repo allows. Installed by sweep.repokit as
.claude/hooks/stray_check.py and run by the gate (config/checks.txt). Exit 1 names the strays.

The layout guard refuses to CREATE a file outside the layout, but a script can write one some other way
and no interception catches every route. So this looks at the filesystem afterwards: any new file outside
the layout, by whatever means it got there, and the session cannot end until it is filed or gone.

It holds no layout of its own: the sweep is session_guard.py's, so the two can never disagree. Rule files
(CLAUDE.md and the like) are left to rule_guard.py, which reports them and never moves them.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from session_guard import sweep
except ImportError:
    sweep = None
try:
    from rule_guard import is_rule_file as rule_file
except ImportError:
    rule_file = None


def main() -> int:
    if sweep is None:
        print("stray_check.py found no .claude/hooks/session_guard.py, so nothing was swept. Install "
              f"layout.repokit again, or tell {OWNER}.")
        return 1
    stray = [path for path in sweep() if not (rule_file and rule_file(path))]
    if not stray:
        return 0
    print(f"{len(stray)} new file(s) outside the layout this repo allows:\n" + "\n".join("  " + path for path in stray[:20])
          + "\nMove each one where it belongs, put it in scratch/, or delete it. A new top-level folder is "
          "the owner's call. The session cannot end while they are there.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
