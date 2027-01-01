"""deck journal: every slot move, model/effort change, retire, in order

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def _journal(a: list, as_json: bool) -> int:
    """The event spine (deck/handoff/spine.py). --as NAME keeps NAME's cursor in DECK_HOME/cursors.json."""
    from deck.handoff import spine
    path = store.path("journal.jsonl")
    if a[:1] == ["verify"]:
        ev = spine.read_all(path)
        bad = spine.verify(ev)
        print(bad or f"journal holds: {len(ev)} events, chain unbroken")
        return 1 if bad else 0
    who, cur_file = _flag(a, "--as", ""), store.path("cursors.json")
    curs = store._read_json(cur_file, {}) if who else {}
    mine = curs.get(who) if who else None
    mine = mine if isinstance(mine, dict) else {"seq": int(mine or 0), "h": ""}  # older cursors were a bare number
    since = _flag(a, "--since", 0)
    cursor, head = (int(since), "") if since else (mine["seq"], mine["h"])
    while True:
        try:
            got = live.call("journal", cursor=cursor, head=head, n=500)
        except OSError:  # link down: the file, with the same catch-up and hash check
            got = spine.catch_up({"journal": {"seq": (spine.tail(path) or {}).get("seq", 0)}}, path, cursor, head, 500)
        if got.get("reset"):
            print(f"deck journal: the journal at {cursor} is not the one {who or 'you'} read (rewritten or started "
                  "over); reading again from the start", file=sys.stderr)
        if got.get("lost"):
            print(f"deck journal: events {got['lost'][0]}..{got['lost'][1]} are no longer kept (rotated away)",
                  file=sys.stderr)
        ev = got.get("events", [])
        for e in ev:
            print(json.dumps(e) if as_json else spine.line(e), flush=True)
        if ev:
            cursor, head = ev[-1]["seq"], ev[-1].get("h", "")
        elif got.get("reset"):
            cursor, head = 0, ""
        if who:
            curs[who] = {"seq": cursor, "h": head}
            store._write_json(cur_file, curs)
        if ev and len(ev) == 500:
            continue  # more to catch up on

        if not _bool(a, "--follow"):
            return 0
        time.sleep(0.2)


def run(a: list, as_json: bool) -> int:
    return _journal(a, as_json)
