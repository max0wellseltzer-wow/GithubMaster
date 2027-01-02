"""deck boot: make a repo start every session with Deck by itself, on any machine, cloud included (commit what it writes)."""
from deck.commands._kit import *  # noqa: F401,F403

USAGE = "[FOLDER] [--no-agents-md]"
JOB = "sessions"
TOOL = None  # deck_boot is written by hand in deck/interfaces/mcp.py
EXAMPLES = [(["--bogus"], "unknown option")]


def run(a: list, as_json: bool) -> int:
    return boot("boot", a)


def boot(cmd: str, a: list) -> int:
    from deck.interfaces import boot as b
    folder = next((x for x in a if not x.startswith("-")), ".")
    bad = [x for x in a if x.startswith("-") and x != "--no-agents-md"]
    if bad:
        p(f"deck {cmd}: unknown option {bad[0]}. Use: deck {cmd} [FOLDER]" + (" [--no-agents-md]" if cmd == "boot" else ""))
        return 2
    p(b.put(folder, agents_md="--no-agents-md" not in a) if cmd == "boot" else b.remove(folder))
    return 0
