"""deck lessons: what keeps recurring across finished work

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "no lessons")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    from deck.remember import memory
    s = core.state()
    ks = [k for k in memory.live_keys(s) if "lesson" in (s["notes"][k].get("tags") or [])]
    _json([{"key": k, "text": s["notes"][k]["text"]} for k in ks]) if as_json else \
        p("\n".join(f"{k}: {s['notes'][k]['text']}" for k in ks) or "no lessons yet (3+ similar tasks make one)")
    return 0
