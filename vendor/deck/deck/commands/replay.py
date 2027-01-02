"""deck replay: run a recorded day (config record: true) through Deck again in a throwaway home: denies, holds, slot moves, context injected

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_roadmap.py',)


def run(a: list, as_json: bool) -> int:
    from deck.fix import replay
    sets = {}
    for kv in _flag(a, "--set", many=True) or []:
        k, _, v = kv.partition("=")
        sets[k] = replay._value(v)
    if not a:
        d = store.path("replay")
        days = sorted(x for x in os.listdir(d) if x.endswith(".jsonl")) if os.path.isdir(d) else []
        p("deck replay FILE [--set KEY=VALUE]...: recorded days (turn recording on: config record true):\n"
          + ("\n".join(os.path.join(d, x) for x in days) or "  none yet"))
        return 2
    got = replay.run(a[0], sets)
    _json(got) if as_json else p(replay.text(got, (f"with {sets}: " if sets else "")))
    return 0
