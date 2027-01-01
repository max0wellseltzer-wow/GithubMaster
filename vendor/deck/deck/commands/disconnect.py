"""deck disconnect: take Deck out of other LLM apps again (only its own entry; the rest of each file stays)."""
from deck.commands._kit import *  # noqa: F401,F403
from deck.commands.connect import _connect

USAGE = "all|APP..."
JOB = "sessions"
TOOL = None  # writes the user's app settings: Max's, from a terminal
EXAMPLES = [([], "deck disconnect all")]


def run(a: list, as_json: bool) -> int:
    return _connect("disconnect", a, as_json)
