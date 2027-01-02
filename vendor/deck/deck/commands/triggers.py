"""deck triggers: the automations: what Deck does by itself when something happens."""
from deck.commands._kit import *  # noqa: F401,F403

USAGE = "[--json]"
JOB = "run"
TOOL = None  # deck_triggers is written by hand in deck/interfaces/mcp.py
EXAMPLES = [([], "TRIGGERS")]


def run(a: list, as_json: bool) -> int:
    from deck.commands.trigger import trigger
    return trigger(["list"] + a, as_json)
