"""Argument and output helpers every command module shares: flags out of an argv list, who is asking, JSON out.

A leaf below the CLI: cli.py, extras.py, kernel.py, operate.py and the rest import these from here, so no lower
module has to import cli.py (the top layer) to read a flag. tests/test_layers.py holds that rule."""
import json
import os
import threading

FOR = threading.local()  # .plan: the if-then plan at work in this thread. What it does is its maker's, whoever's process it runs in


def flag(argv: list, name: str, default=None, many: bool = False):
    """Take every `name VALUE` out of argv. The last value (or all with many=True); default when absent."""
    vals = []
    while name in argv:
        i = argv.index(name)
        vals.append(argv[i + 1] if i + 1 < len(argv) else "")
        del argv[i:i + 2]
    return vals if many else (vals[-1] if vals else default)


def boolean(argv: list, name: str) -> bool:
    """Take `name` out of argv; True when it was there."""
    if name in argv:
        argv.remove(name)
        return True
    return False


def sid() -> str:
    """This Claude session's id, or '' for Max at a terminal."""
    return os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("DECK_SESSION") or ""


def who() -> str:
    """Who is acting: Max's name, or 'claude LABEL' for a session."""
    from deck.base import core, people
    from deck.run import runner
    if not runner.is_agent():
        return people.me()
    s = sid()
    label = core.state()["sessions"].get(s, {}).get("label") if s else ""
    return "claude " + (label or s[:8])


def actor() -> str:
    """Who acts, told apart for sure (two sessions may share a label): a session's id ('' when it has none), else the
    person's name. A plan acts for its maker ('' in one an older Deck wrote)."""
    plan = getattr(FOR, "plan", None)
    if plan:
        return plan.get("by", "")
    from deck.base import people
    from deck.run import runner
    return sid() if runner.is_agent() else people.me()


def signed(text: str) -> str:
    """An instruction for another session, with its sender when that is a session: only the user speaks unsigned."""
    from deck.run import runner
    return f"(from another session, {who()}, not from the user) {text}" if text.strip() and runner.is_agent() else text


def out_json(x) -> None:
    print(json.dumps(x, indent=1, ensure_ascii=False))
