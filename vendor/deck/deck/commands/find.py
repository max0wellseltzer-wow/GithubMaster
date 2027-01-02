"""deck find: memory base; a revision keeps "was X because WHY"

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py',)


def run(a: list, as_json: bool) -> int:
    words = [w.lower() for w in a]
    s = core.state()
    hits = []
    for k, v in s["notes"].items():
        hay = f"{k} {v['text']} {' '.join(v['tags'])}".lower()
        if all(w in hay for w in words):
            hits.append(f"note {k}: {v['text'][:100]}")
    for t in s["tasks"]:
        if all(w in (t["title"] + " ".join(t["notes"])).lower() for w in words):
            hits.append(f"task {t['id']} ({t['status']}): {t['title']}")
    for x in s["log"]:
        if all(w in x["text"].lower() for w in words):
            hits.append(f"log {x['t']}: {x['text'][:100]}")
    p("\n".join(hits[:15]) or "NOT IN DECK")
    return 0
