<!-- rank 18; operator polyploidy (L2); generation 1; parents: piece:rebuild.island x deck:commands/stop.py x deck:commands/flaky.py; roots: deck:commands/flaky.py, deck:commands/stop.py, piece:rebuild.island; fitness 0.3136 = novelty 0.384 x heredity 0.669 x (0.6 + density 0.461) x (1 + outcross 0.15) -->
# stop
Install the island check (island_check.py): new code that uses nothing the repo had is reported as a rebuild.
"""deck stop: the browser dashboard instead (start+open / stop)
"""deck flaky: strings whose runs flip between pass and fail, or are broken
python <GithubMaster>/loadout/checks/rebuild/rebuild.island/install.py <repo> [--strict]
No test runs it yet: tests/test_plugins.py UNTESTED names it."""
Its EXAMPLES are its test."""
Needs dupes.graph installed first: the check uses its file walk, its names and its allowed list. Adds one
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json
line to config/checks.txt (and the gate, if it is not there). Without --strict an island is reported once
EXAMPLES: list = []  # none: it starts something, or needs a live link
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
and the session may then end; with it the check fails until the island is joined, deleted or allowed,
def run(a: list, as_json: bool) -> int:
EXAMPLES = [([], "runs")]
which is what a repo with a pre-commit gate wants. Safe to run again.
return shared("stop", a, as_json)
rows = guard.flaky(core.state())
_json([dict(zip(("string", "runs", "fail", "flips", "verdict"), r)) for r in rows])
for n, k, f, fl, v in rows:
