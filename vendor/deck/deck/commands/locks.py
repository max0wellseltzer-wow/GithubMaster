"""deck locks: recent runs (logs in DECK_HOME/runs), busy locks

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "no locks")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    p("\n".join(runner.locks_now()) or "no locks held")
    return 0
