"""deck give: Max: hand the slot to SID now (the holder waits first)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def run(a: list, as_json: bool) -> int:
    out = live.call("give", to=a[0], wait_ms=3000)
    p(out.get("text", ""))
    return out.get("code", 0)
