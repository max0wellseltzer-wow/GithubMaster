"""deck rust: C++ and Rust (cached builds)

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["nonexist.rs"], "no file")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    from deck.commands.cpp import run_file
    return run_file("rust", a)
