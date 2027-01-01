"""deck connect: Deck in the other LLM apps on this machine (Claude Desktop, Cursor, Windsurf, VS Code, Gemini CLI, Codex)."""
from deck.commands._kit import *  # noqa: F401,F403

USAGE = "[all|APP...] [--json]"
JOB = "sessions"
TOOL = None  # deck_connect is written by hand in deck/interfaces/mcp.py
EXAMPLES = [([], "LLM APPS on this machine")]


def run(a: list, as_json: bool) -> int:
    return _connect("connect", a, as_json)


def _connect(cmd: str, a: list, as_json: bool) -> int:
    from deck.interfaces import connect
    if cmd == "connect" and not a:
        _json(connect.status()) if as_json else print(connect.text())
        return 0
    if not a:
        print("deck disconnect all | deck disconnect APP")
        return 2
    for n in connect.names(a):
        print(connect.add(n) if cmd == "connect" else connect.remove(n))
    if cmd == "connect" and a == ["all"] and not connect.names([]):
        print("no LLM app found on this machine (deck connect lists the ones Deck knows)")
    return 0
