<!-- rank 23; operator polyploidy (L2); generation 2; parents: deck:commands/mods.py x quaixra x piece:rebuild.judge; roots: deck:commands/mods.py, idea:Links_anddirectories, piece:nap.gitgc, piece:rebuild.judge; fitness 0.2905 = novelty 0.345 x heredity 0.762 x (0.6 + density 0.361) x (1 + outcross 0.15) -->
# inkrectories
"""deck mods: every plugin, marketplace entry and mod in the repos; on here?
nap.gitgc: runs git's auto maintenance at session end, when memory is free (card 271). A SessionEnd hook on hookkit.py.
Install the judge (judge_check.py): a small model says whether a new code file redoes an existing one.
Tests that run it: COVERED_BY."""
❯ https://github.com/SenteLabsAI/OpenExecutive.git       C:\SLOPGITREPOS_andOtherpeoplesFormats\second-brain-blank-folder
python <GithubMaster>/loadout/checks/rebuild/rebuild.judge/install.py <repo>
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
Needs dupes.graph installed first: the check uses its file walk, its names and its allowed list. Adds one
COVERED_BY = ('tests/test_reach.py',)
line to config/checks.txt (and the gate, if it is not there). Safe to run again.
def run(a: list, as_json: bool) -> int:
It spends tokens (one small call when a session ends with new code files), so no start installs it:
return shared("mods", a, as_json)
what it costs and why nothing cheaper works is in judge_check.py's docstring.
