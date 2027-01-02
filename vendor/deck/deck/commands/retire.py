"""deck retire: hold a bloated session; print its fresh start (--restart opens it)

Moved unchanged from deck/base/cli.py's dispatch. Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "pass"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def _retire(a: list, swap: bool = False) -> int:
    """retire: hold a bloated session and hand its card to a fresh one. swap: the same, onto another model/effort,
    so the new model reads a ~1.5 KB card instead of re-reading the whole context at a full cache write."""
    from deck.handoff import card, fresh
    model, effort = _flag(a, "--model", ""), _flag(a, "--effort", "")
    try:
        got = live.call("retire", to=a[0], wait_ms=3000)
    except OSError:  # cloud, or the link is down: the shared state knows the session, the card needs no link
        s0 = core.state()
        hits = [k for k in s0["sessions"] if k.startswith(a[0])] if a else []
        if len(hits) != 1:
            print(f"{len(hits)} sessions match {a[0] if a else ''!r} (the live link is down; deck sessions lists them)")
            return 2
        got = {"sid": hits[0], "last": ""}
    if got.get("code"):
        print(got.get("text", ""))
        return 2
    sid = got["sid"]
    s = core.state()
    if sid in s["sessions"]:
        core.change("session_hold", sid=sid, reason=("swapped to " + (model or effort)) if swap else
                    "retired: its context grew past what its task needs")
        s = core.state()
    cwd = (s["sessions"].get(sid) or {}).get("cwd", "")
    text = card.build(s, sid, got.get("last", ""), cwd, model)
    md, run = fresh.save(sid, text, cwd, model, effort)
    if (swap or _bool(a, "--restart")) and runner.here() == "desktop":
        print(fresh.launch(run) + f" (card {card.stamp(text)}, {len(text.encode())} bytes: {md})")
    else:
        print(f"Paste this into a NEW session{' on ' + model if model else ''} (also saved: {md}):\n")
        print(text)
    return 0


def shared(cmd: str, a: list, as_json: bool) -> int:
    """The body retire, swap share (one branch of cli.py's dispatch before)."""
    return _retire(a, swap=cmd == "swap")


def run(a: list, as_json: bool) -> int:
    return shared("retire", a, as_json)
