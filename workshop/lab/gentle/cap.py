"""cap: the width dial of a real session. A PreToolUse hook (sip_hook.py) rewrites every Read so that it takes
at most 40 lines, and BASH_MAX_OUTPUT_LENGTH cuts what any command gives back to 2,000 characters, so a 160-line
file comes in sips whichever way it is read. The first run (2026-12-10) capped Read alone and measured nothing:
29 of 30 looks at the file were `cat` through Bash, which the hook never saw. What is counted: the list price of
the whole session."""
import sys
from pathlib import Path

KIND = "live dial (hook)"
DIAL = "width"
BET = ("Capping every read at 40 lines makes more turns, and each turn reads the whole context from the cache "
       "again, so the capped session costs MORE, not less, on a 200-line file.")
MEANS = "A sip saves only when it lets you stop early; sipping a file you need all of costs a turn a sip."

HOOK = {"type": "command", "command": f'"{sys.executable}" "{Path(__file__).resolve().parent / "sip_hook.py"}" 40'}
ARMS = {"reads as it likes": {},
        "40 lines a read": {"settings": {"hooks": {"PreToolUse": [{"matcher": "Read", "hooks": [HOOK]}]}},
                            "env": {"BASH_MAX_OUTPUT_LENGTH": "2000"}}}
URGENT, GENTLE = "reads as it likes", "40 lines a read"
