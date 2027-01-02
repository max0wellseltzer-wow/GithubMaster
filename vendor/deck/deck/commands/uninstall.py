"""deck uninstall: Claude Code hooks + the deck MCP server (lean: memory off, other-session tools denied)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py', 'tests/test_panel.py')


def run(a: list, as_json: bool) -> int:
    folder = next((x for x in a if not x.startswith("-")), "")
    bad = [x for x in a if x.startswith("-") and x not in ("--everywhere", "--user")]
    if bad:  # a typo must not fall through to taking Deck out of every session
        p(f"deck uninstall: unknown option {bad[0]}. Use: deck uninstall [--everywhere] | deck uninstall FOLDER")
        return 2
    p(hooks.uninstall(folder) if folder else hooks.uninstall_everywhere())
    return 0
