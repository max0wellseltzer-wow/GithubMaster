"""deck notes: memory base; a revision keeps "was X because WHY"

Its EXAMPLES are its test (it runs on the test's empty home)."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "")]  # an empty home lists no notes; the example proves it runs
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    for k, v in sorted(core.state()["notes"].items()):
        p(f"{k}: {v['text'][:90]}")
    return 0
