"""deck unboot: take out of a repo only what deck boot wrote."""
from deck.commands._kit import *  # noqa: F401,F403
from deck.commands.boot import boot

USAGE = "[FOLDER]"
JOB = "sessions"
TOOL = None  # changes a repo's committed files: Max's call
EXAMPLES = [(["--bogus"], "unknown option")]


def run(a: list, as_json: bool) -> int:
    return boot("unboot", a)
