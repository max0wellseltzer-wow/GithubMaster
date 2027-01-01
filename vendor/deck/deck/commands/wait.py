"""deck wait: block until this session holds the slot (no turns spent waiting). Exit 0 yours, 4 timed out."""
import time

from deck.base import args
from deck.sessions import live

USAGE = "[--max S] [--session SID]"
JOB = "sessions"
TOOL = None  # deck_wait is in deck/interfaces/mcp.py
EXAMPLES = [([], "no session id")]


def run(a: list, as_json: bool) -> int:
    sid = args.flag(a, "--session", "") or args.sid()
    if not sid:
        print("deck wait: no session id (CLAUDE_CODE_SESSION_ID or --session)")
        return 2
    end = time.time() + float(args.flag(a, "--max", 600) or 600)
    pause = 0.25
    while True:
        got = live.call("write", sid, wait_ms=1500)
        if got.get("ok"):
            print("the slot is yours: do the deep work now")
            return 0
        if "retired" in str(got.get("deny", "")):
            print(got["deny"])
            return 2
        if time.time() >= end:
            print(str(got.get("deny", "")).replace("deck: ", "deck wait: timed out; ", 1))
            return 4
        time.sleep(min(pause, max(end - time.time(), 0)))
        pause = min(pause * 1.5, 2.0)
