"""Caveman only where a person reads: a one-line style reminder on a prompt that asks something, none on a build order. Ticket 22: TIE everywhere, no preset uses it (lean-talk uses the plugin).

    python <GithubMaster>/loadout/kits/shrink/caveman/caveman.gate/install.py <repo> [--style gloss|terse]
    python install.py --selftest

UserPromptSubmit. A question or a request to explain gets one line (about 25 tokens); every other prompt gets nothing.
The text and the measures are in ../cave_line.py; the shared install in ../cave_install.py. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cave_install  # noqa: E402

if __name__ == "__main__":
    sys.exit(cave_install.main("--prompt", "caveman.gate", __doc__))
