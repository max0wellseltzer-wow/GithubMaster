"""Caveman only once a session is long: nothing on the first two prompts, then caveman's full ultracave rules once and a one-line reminder on each prompt after. Ticket 22: TIE everywhere, no preset uses it (lean-talk uses the plugin).

    python <GithubMaster>/loadout/kits/shrink/caveman/caveman.later/install.py <repo> [--style gloss|terse]
    python install.py --selftest

UserPromptSubmit. Reads the rules from the installed caveman plugin (CORE without it); again after a compaction.
Ticket 22-E2: the plugin's rules cost more on reply 1 and less on every later reply; one-question sessions pay nothing.
The text and the measures are in ../cave_line.py; the shared install in ../cave_install.py. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cave_install  # noqa: E402

def selftest() -> int:
    """cave_install.selftest for this event: installed into a throwaway git repo, an unknown style refused with
    nothing written, the hook once, the style in the env, a second install changes nothing, the hook speaks."""
    return cave_install.selftest("--later", "caveman.later")


if __name__ == "__main__":
    sys.exit(cave_install.main("--later", "caveman.later", __doc__))
