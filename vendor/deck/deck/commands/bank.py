"""deck bank: repeated shell output: the same output becomes a pointer, a changed one only its changed lines

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_bank.py',)


def shared(cmd: str, a: list, as_json: bool) -> int:
    """The body bank, protocol, packet, packets share (one branch of cli.py's dispatch before)."""
    from deck.run import bankcli
    return bankcli.run(cmd, a, as_json)


def run(a: list, as_json: bool) -> int:
    return shared("bank", a, as_json)
