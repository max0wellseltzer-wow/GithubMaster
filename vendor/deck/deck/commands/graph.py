"""deck graph: code graphs (graphify) of every repo

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_reach.py',)


def shared(cmd: str, a: list, as_json: bool) -> int:
    """The body graph, vault, mods, packs, fractal share (one branch of cli.py's dispatch before)."""
    import importlib
    return importlib.import_module(f"deck.remember.{cmd}").cli(a + ["--json"] * as_json)


def run(a: list, as_json: bool) -> int:
    return shared("graph", a, as_json)
