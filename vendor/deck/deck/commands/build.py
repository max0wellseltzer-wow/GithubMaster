"""deck build: build a C++ or Rust project (Cargo.toml -> cargo, CMakeLists.txt -> cmake)

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["nonexist-dir"], "no Cargo.toml")]
COVERED_BY = ()


def project(cmd: str, a: list) -> int:
    """Shared with deck/commands/native_test.py: the same body, another tool."""
    code, out = lang.project(cmd, os.path.abspath(a[0] if a else "."))
    lines = out.rstrip().splitlines()
    p("\n".join(lines[-25:]) if code else (lines[-1] if lines else "ok"))
    p(f"{cmd}: {'ok' if code == 0 else f'FAILED ({code})'}")
    return code


def run(a: list, as_json: bool) -> int:
    return project("build", a)
