"""deck strings: one-push command strings

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "deck-selftest")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    if as_json:
        _json({k: {x: v.get(x) for x in ("about", "where", "confirm", "steps")} for k, v in runner.all_strings().items()})
        return 0
    for name, spec in runner.all_strings().items():
        p(f"{name:<18} {spec.get('where', 'any'):<7} {'confirm ' if spec.get('confirm') else ''}{spec.get('about', '')}")
    return 0
