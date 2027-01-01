"""deck get: memory base; a revision keeps "was X because WHY"

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py', 'tests/test_memory.py', 'tests/test_roadmap.py')


def run(a: list, as_json: bool) -> int:
    from deck.remember import memory
    hist = _bool(a, "--history")
    v = core.state()["notes"].get(a[0])
    if not v:
        p(f"no note {a[0]}")
        return 2
    memory.mark([a[0]], "used")
    memory.used_by(_sid(), a[0])
    if runner.is_agent() and _sid():  # found by searching, not given: recall missed it (step 2)
        memory.miss(core.state(), _sid(), a[0], "searched")
    p(v["text"] + memory.trust_mark(core.state(), a[0], os.getcwd()))
    from deck.remember import links
    out_, in_ = links.of(v["text"]), links.backlinks(core.state(), a[0])
    if out_ or in_:
        p("  links: " + (", ".join(out_) or "-") + " | linked from: " + (", ".join(in_) or "-"))
    for e in v.get("errata") or []:
        p(f"  ERRATUM ({e.get('t', '')[:10]}{', ' + e['by'] if e.get('by') else ''}): {e['text']}")
    if hist:
        for i, h in enumerate(reversed(v.get("history") or []), 1):
            p(f"  was ({h.get('t', '')[:10]}): {h['text']}" + (f"  because {h['why']}" if h.get("why") else "")
              + "".join(f"  ERRATUM: {e['text']}" for e in h.get("errata") or []))
    return 0
