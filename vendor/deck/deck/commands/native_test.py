"""deck native-test: run a C++ or Rust project's tests (cargo test, or cmake + ctest); not Deck's own tests

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = "DIR"
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["nonexist-dir"], "no Cargo.toml")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    from deck.commands.build import project
    return project("test", a)
