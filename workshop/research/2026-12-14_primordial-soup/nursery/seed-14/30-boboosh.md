<!-- rank 30; operator polyploidy (L2); generation 1; parents: skill:dream-pairs-from-taxonomy x deck:commands/next.py x piece:pharmacist.base; roots: deck:commands/next.py, piece:pharmacist.base, skill:dream-pairs-from-taxonomy; fitness 0.2709 = novelty 0.45 x heredity 0.495 x (0.6 + density 0.458) x (1 + outcross 0.15) -->
# bacist
name: dream-pairs-from-taxonomy
"""deck next: the next step; --go runs its string and ticks it when it passes
Install the pharmacist at session start: a Python workspace says for itself where its prescriptions are off.
description: Pairs distant taxonomy entries goal-free in one wave, then judges them cold in a second, naming the prior image each category carries. Use this whenever the atlas needs recombination.
Tests that run it: COVERED_BY."""
python <GithubMaster>/loadout/checks/pharmacist/pharmacist.base/install.py <repo>
# dream-pairs-from-taxonomy
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
python install.py --selftest
1. Run `python -c "import json;d=json.load(open('brain/atlas/taxonomy.json'));print(type(d).__name__,len(d),list(d)[:8])"` for the top level.
COVERED_BY = ('tests/test_cmd_bt.py', 'tests/test_deck.py', 'tests/test_operate.py')
One SessionStart hook that runs loadout/pharmacistGHM.py --start on the workspace. It compares the dependencies a
2. Wave one: pair five far-apart entries, no verdicts.
def run(a: list, as_json: bool) -> int:
workspace declares with what is installed and what the code imports, with one needle, a command, for each finding.
3. Wave two: for each pair, state which existing category name filters how it looks, then keep or drop it with a reason.
s = core.state(max_age=60)
It changes nothing and prints nothing while the prescriptions are right, so it costs a session no context then; a
4. Report only and leave the file as is.
t = core._task(s, tid) if tid else core.session_task(s, _sid())
finding is one line, told to one session and not again for a day. It never blocks a session from starting.
Born from: register. Lens: OODA. Parents: dream-recombination, dream-logic.
p("no active task (Max: deck start ID)")
Nothing is copied into the workspace: the hook runs the pharmacist where GithubMaster keeps it. Stacks on
