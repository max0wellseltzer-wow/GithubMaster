"""deck pool: warm workers; one that outgrows its task is reborn from its card

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def _pool(a: list, as_json: bool) -> int:
    """Warm standby workers (deck/sessions/pool.py): up N, run TASK, down, or the list."""
    from deck.handoff import card
    model, effort, cwd = _flag(a, "--model", ""), _flag(a, "--effort", ""), _flag(a, "--cwd", "")
    routed = not _bool(a, "--no-route")  # Deck routes by itself (deck/handoff/route.py); --no-route or --model skips it
    cwd = os.path.abspath(os.path.expanduser(cwd)) if cwd else ""
    sub = a[0] if a else ""
    if sub == "up":
        print(live.call("pool_up", n=int(a[1]) if len(a) > 1 else 1, model=model, effort=effort, cwd=cwd,
                        wait_ms=5000).get("text", ""))
    elif sub == "run":
        after, pair = _flag(a, "--after", ""), _bool(a, "--pair")  # crossdock and symbiosis: deck/sessions/paid.py
        task = " ".join(a[1:])
        key = ""
        if routed and not model and not (after or pair):  # every dial routed by code; the ledger row is written when the worker answers
            from deck.sessions import dials
            from deck.handoff import route
            key = f"pool:{int(time.time() * 1000)}"
            got = route.decide(task, key, {"cwd": cwd})
            learned = lambda d: got["router"][d] not in ("fixed",) or got["route"][d] != dials.fixed(d, got["kind"], got["risk"])  # noqa: E731
            model = got["route"]["model"] if learned("model") else ""  # no evidence yet: any warm worker will do
            effort = effort or (got["route"]["effort"] if learned("effort") else "")
            said = f"route: {got['kind']}/{got['risk']} -> {model or 'any'}:{effort or 'any'} ({got['why']['model']})"
        text = card.build(core.state(), model=model) + "\n\nTASK: " + task
        print(live.call("pool_run", text=text, model=model, effort=effort, cwd=cwd, route_key=key, after=after,
                        pair=pair, wait_ms=5000).get("text", ""))
        if key:
            print(said)
    elif sub == "say":
        print(live.call("pool_say", wid=a[1], text=" ".join(x for x in a[2:] if not x.startswith("--")),
                        wait_ms=8000).get("text", ""))
    elif sub == "down":
        print(live.call("pool_down", wait_ms=5000).get("text", ""))
    else:
        rows = live.call("pool", wait_ms=2000).get("rows", [])
        if as_json:
            print(json.dumps(rows, indent=1))
            return 0
        for r in rows:
            print(f"{r['id']:4} {r['state']:8} {r['model'] or 'default':18} {r['age']:5}s  {r['task'][:50]}"
                  + (f"  -> {r['result'][:80]}" if r.get("result") else ""))
        if not rows:
            print("pool: empty. deck pool up 2 [--model M] [--cwd DIR]")
    return 0


def run(a: list, as_json: bool) -> int:
    return _pool(a, as_json)
