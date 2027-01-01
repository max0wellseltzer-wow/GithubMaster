"""deck wake: see `deck help wake`

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py', 'tests/test_xbreed3.py')


def run(a: list, as_json: bool) -> int:
    if runner.is_agent() and core.state().get("andon"):
        p("deck: the line is stopped (andon); only the user wakes a session now")
        return 3
    held = [k for k, v in core.state()["sessions"].items() if a[0] and k.startswith(a[0]) and v.get("status") == "held"]
    if runner.is_agent() and held == [_sid()]:
        p("deck: a held session does not wake itself; the user does. Say why it should go on: deck appeal TEXT")
        return 3
    p(c("session_wake", sid=a[0]))
    return 0
