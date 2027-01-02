"""deck forget: see `deck help forget`

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["zzz"], "0 sessions match")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    p(c("session_end", sid=a[0]))
    return 0
