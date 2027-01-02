"""deck cpp: C++ and Rust (cached builds)

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["nonexist.cpp"], "no file")]
COVERED_BY = ()


def run_file(cmd: str, a: list) -> int:
    """Shared with deck/commands/rust.py: the same body, another tool."""
    code, out = lang.run_file(a[0], cmd, " ".join(a[1:]), cwd=os.getcwd())
    p(out.rstrip())
    return code


def run(a: list, as_json: bool) -> int:
    return run_file("cpp", a)
