<!-- rank 32; operator polyploidy (L2); generation 1; parents: preset:t20-force-receipt-cage x deck:commands/next.py x piece:pharmacist.base; roots: deck:commands/next.py, piece:pharmacist.base, preset:t20-force-receipt-cage; fitness 0.2774 = novelty 0.437 x heredity 0.528 x (0.6 + density 0.445) x (1 + outcross 0.15) -->
# force
PRESET t20-force-receipt-cage (ticket 20 arm on t20-pc plus skills.forced)
"""deck next: the next step; --go runs its string and ticks it when it passes
Install the pharmacist at session start: a Python workspace says for itself where its prescriptions are off.
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
Tests that run it: COVERED_BY."""
python <GithubMaster>/loadout/checks/pharmacist/pharmacist.base/install.py <repo>
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
python install.py --selftest
3. Wide reading goes to a subagent (haiku) that returns a card, not the files. Library docs through context7.
COVERED_BY = ('tests/test_cmd_bt.py', 'tests/test_deck.py', 'tests/test_operate.py')
One SessionStart hook that runs loadout/pharmacistGHM.py --start on the workspace. It compares the dependencies a
4. Tests: `pytest -q`; a failing run comes cut to its evidence with a path to the rest. Do not rerun to see more: grep the file.
def run(a: list, as_json: bool) -> int:
workspace declares with what is installed and what the code imports, with one needle, a command, for each finding.
5. Task changes: /clear. The state packet brings the work back. No model or effort switch mid-task.
s = core.state(max_age=60)
It changes nothing and prints nothing while the prescriptions are right, so it costs a session no context then; a
6. End: three lines (RESULT / FILES / OPEN).
t = core._task(s, tid) if tid else core.session_task(s, _sid())
finding is one line, told to one session and not again for a day. It never blocks a session from starting.
p("no active task (Max: deck start ID)")
Nothing is copied into the workspace: the hook runs the pharmacist where GithubMaster keeps it. Stacks on
