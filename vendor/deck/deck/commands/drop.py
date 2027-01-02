"""deck drop: strings waiting for Max / the desktop

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["Q99"], "no Q99")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    p(c("queue_set", qid=a[0], status="dropped"))
    return 0
