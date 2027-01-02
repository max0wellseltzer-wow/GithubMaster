"""deck sessions: see `deck help sessions`

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["--json"], "[]")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    if as_json:
        _json(core.board(core.state())["sessions"])
        return 0
    for sid, se in core.state()["sessions"].items():
        p(f"{sid[:8]} {se.get('label', ''):<12} {se.get('kind', '?'):<7} {se['status']:<7} {se.get('task') or '-':<5} {se.get('reason', '')}"
          + (f"  {se['link']}" if se.get("link") else f"  claude --resume {sid}" if se["status"] == "held" else ""))
    return 0
