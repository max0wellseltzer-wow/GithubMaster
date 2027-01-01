"""deck worker: strings waiting for Max / the desktop

Its EXAMPLES are its test (`deck worker --once` on the test home's empty queue)."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["--once"], "")]  # one pass over an empty queue
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    runner.worker(once=_bool(a, "--once"), every=float(_flag(a, "--every", 20)))
    return 0
