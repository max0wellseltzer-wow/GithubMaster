"""Caveman for helpers: a subagent's final report is written as fragments, so the parent carries less. Ticket 22: TIE everywhere, no preset uses it (lean-talk uses the plugin).

    python <GithubMaster>/loadout/kits/shrink/caveman/caveman.sub/install.py <repo> [--style gloss|terse]
    python install.py --selftest

SubagentStart. The parent session's own replies are not changed.
The text and the measures are in ../cave_line.py; the shared install in ../cave_install.py. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cave_install  # noqa: E402

if __name__ == "__main__":
    sys.exit(cave_install.main("--sub", "caveman.sub", __doc__))
