"""cap: the width dial of a real session. A PreToolUse hook (sip_hook.py) rewrites every Read so that it takes
at most 40 lines, and BASH_MAX_OUTPUT_LENGTH cuts what any command gives back to 2,000 characters (about 80 lines
of this 163-line file; Claude Code keeps the full output in a file and shows the start and the path). Grep is
not capped. The first run (2026-12-10) capped Read alone and measured nothing: 29 of 30 looks at the file were
`cat` through Bash, which the hook never saw; its readings were replaced by this design's, so the bet below was
written before the first run, not before this one. The arm turns two dials at once, and they are not told apart
here. What is counted: the cost, as the CLI prices it, of the whole session."""
import sys
from pathlib import Path

KIND = "live dial (hook)"
DIAL = "width"
BET = ("Capping every read at 40 lines makes more turns, and each turn reads the whole context from the cache "
       "again, so the capped session costs MORE, not less, on a 200-line file.")
MEANS = ("On a 163-line file, cutting what a look gives back made the session look again: 7.0 requests against 3.6 "
         "and 60% more cost. Whether a cap pays on a file too big to take whole was not tested.")
EDGE = ("the whole file costs less than one more request (each request reads the session's context from the cache "
        "again), so on this file any cap that causes one more look must cost more; a cap can pay only when what "
        "it spares is worth more than that")

HOOK = {"type": "command", "command": f'"{sys.executable}" "{Path(__file__).resolve().parent / "sip_hook.py"}" 40'}
ARMS = {"reads as it likes": {},
        "Read cut to 40 lines, Bash output to 2,000 characters": {"settings": {"hooks": {"PreToolUse": [{"matcher": "Read", "hooks": [HOOK]}]}},
         "env": {"BASH_MAX_OUTPUT_LENGTH": "2000"}}}
URGENT, GENTLE = "reads as it likes", "Read cut to 40 lines, Bash output to 2,000 characters"
