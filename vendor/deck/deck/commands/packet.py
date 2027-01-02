"""deck packet: state packets: checkpoints generated from the state, append-only, with quality tests and a staleness check

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "pass"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "STATE PACKET")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    from deck.commands.bank import shared
    return shared("packet", a, as_json)
