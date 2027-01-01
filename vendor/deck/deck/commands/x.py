"""deck x: look in 1 call (C++ engine when built: deck x build)

No test runs it through deck: tests/test_plugins.py UNTESTED names it."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []  # it writes bytes to stdout.buffer; tests/test_blocks.py tests deck/remember/blocks.py
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    from deck.remember import blocks
    return blocks.main(a)
