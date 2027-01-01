"""deck lock: the slot across machines: a git push is the lock, epoch fences

tests/test_small_join.py runs it on two machines; it has no example, so tests/test_plugins.py UNTESTED names it."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []  # none: it starts something, or needs a live link
COVERED_BY = ()


def _terminal() -> str:
    """Who holds the slot from a plain terminal: the person, the machine, and four letters that stand for this Deck's
    folder: the user has one name on all their machines."""
    import hashlib
    from deck.remember import memory
    folder = hashlib.sha256(os.path.normcase(os.path.realpath(store.home())).encode()).hexdigest()[:4]
    return re.sub(r"\s+", "-", f"{people.me()}@{memory.machine()}-{folder}")  # a claim's text is `who time`


def _name(sid: str) -> str:
    return sid if "@" in sid else sid[:8]


def _old(sid: str) -> str:
    """How the user gives back a slot that a Deck before _terminal() took: it named every plain terminal max."""
    return "; an older Deck took it at a plain terminal. If that was you: deck lock release --sid max" \
        if sid == "max" and not runner.is_agent() else ""


def run(a: list, as_json: bool) -> int:
    from deck.sessions import claims
    remote, sid = _flag(a, "--remote", "origin"), _flag(a, "--sid", "") or _sid() or _terminal()
    sub = a[0] if a and not a[0].startswith("--") else ""
    got = (claims.who(os.getcwd(), remote) if sub == "who" else claims.release(sid, os.getcwd(), remote)
           if sub == "release" else claims.claim(sid, os.getcwd(), remote))
    if sub != "who" and (got.get("won") or got.get("released")):  # the live link's fence knows at once
        try:
            live.call("fence_note", cwd=os.getcwd(), remote=remote, wait_ms=1000,
                      got={"epoch": got["epoch"], "sid": "" if sub == "release" else sid, "free": sub == "release"})
        except OSError:
            pass
    if as_json:
        _json(got)
    elif sub == "who":
        p("slot free" if got["free"] else f"slot: {_name(got['sid'])} (epoch {got['epoch']}){_old(got['sid'])}")
    elif sub == "release":
        p(f"released (epoch {got['epoch']})" if got.get("released") else "not yours to release" + (
            f": held by {_name(got['sid'])} (epoch {got['epoch']}){_old(got['sid'])}" if got["sid"] else ""))
    else:
        p(f"slot is yours, epoch {got['epoch']}" if got["won"] else
          f"held by {_name(got['sid'])} (epoch {got['epoch']}){_old(got['sid'])}")
    return 0 if got.get("won", got.get("released", True)) else 3
