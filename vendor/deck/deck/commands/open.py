"""deck open: the browser dashboard instead (start+open / stop)

No test runs it yet: tests/test_plugins.py UNTESTED names it."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []  # none: it starts something, or needs a live link
COVERED_BY = ()


def shared(cmd: str, a: list, as_json: bool) -> int:
    """The body open, shortcut, unshortcut, stop share (one branch of cli.py's dispatch before)."""
    from deck.interfaces import desktop
    if cmd == "open":
        p(desktop.open_ui(int(_flag(a, "--port", desktop.PORT))))
    elif cmd == "shortcut":
        p(f"icon made: {desktop.make_shortcut()}  (double-click it to open Deck)")
    elif cmd == "unshortcut":
        p(f"removed: {desktop.remove_shortcut()}")
    else:
        p(desktop.stop(int(_flag(a, "--port", desktop.PORT))))
    return 0


def run(a: list, as_json: bool) -> int:
    return shared("open", a, as_json)
