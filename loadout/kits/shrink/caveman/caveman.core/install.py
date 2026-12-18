"""Caveman made constant by a hook: about 70 tokens of reply rules at every start, /clear, resume and compaction. Ticket 22: gloss and terse TIE everywhere. --style tight (2026-12-18, workshop/research/2026-12-18_caveman-vs-raw, on spark-long, sonnet): a ten-question session $0.094 against $0.107 (-12%, every run under every run without it), reply words 678 against 1,188, facts 119/120 against 236/240; a build session a TIE ($0.108 against $0.111) with every check passed; over 30 turns -18%, every run under; on haiku a TIE. Its steps clause was strengthened that day (how-to replies had lost beginner facts): with it ten questions are -5% (a TIE on cost), 30% fewer reply words, how-to replies as complete as without it. spark-long and the talk stack use it.

    python <GithubMaster>/loadout/kits/shrink/caveman/caveman.core/install.py <repo> [--style gloss|terse|tight]
    python install.py --selftest

No plugin needed. SessionStart gives the rules once per session start, so the cache pays for them once.
The text and the measures are in ../cave_line.py; the shared install in ../cave_install.py. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cave_install  # noqa: E402

def selftest() -> int:
    """cave_install.selftest for this event: installed into a throwaway git repo, an unknown style refused with
    nothing written, the hook once, the style in the env, a second install changes nothing, the hook speaks."""
    return cave_install.selftest("--start", "caveman.core")


if __name__ == "__main__":
    sys.exit(cave_install.main("--start", "caveman.core", __doc__))
