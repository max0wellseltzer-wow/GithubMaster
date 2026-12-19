"""Caveman for helpers: a subagent's final report is written as fragments, so the parent carries less. Ticket 22: TIE, but no helper ran there. Measured with helpers 2026-12-18 (workshop/research/2026-12-18_caveman-vs-raw/helpers.py, 3 helpers a session, sonnet): $0.236 against $0.226 (+4%, a TIE), the reports no shorter (10,881 characters against 10,164). No preset uses it.

    python <GithubMaster>/loadout/kits/shrink/caveman/caveman.sub/install.py <repo> [--style gloss|terse]
    python install.py --selftest

SubagentStart. The parent session's own replies are not changed.
The text and the measures are in ../cave_line.py; the shared install in ../cave_install.py. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cave_install  # noqa: E402

def selftest() -> int:
    """cave_install.selftest for this event: installed into a throwaway git repo, an unknown style refused with
    nothing written, the hook once, the style in the env, a second install changes nothing, the hook speaks."""
    return cave_install.selftest("--sub", "caveman.sub")


if __name__ == "__main__":
    sys.exit(cave_install.main("--sub", "caveman.sub", __doc__))
