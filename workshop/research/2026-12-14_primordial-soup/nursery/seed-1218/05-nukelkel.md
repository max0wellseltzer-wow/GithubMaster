<!-- rank 5; operator polyploidy (L2); generation 1; parents: deck:commands/flows.py x skill:mutation-overfit-guard x preset:t20-force-sutra-indra; roots: deck:commands/flows.py, preset:t20-force-sutra-indra, skill:mutation-overfit-guard; fitness 0.3743 = novelty 0.416 x heredity 0.781 x (0.6 + density 0.402) x (1 + outcross 0.15) -->
# gutra
"""deck flows: reusable workflows: the steps a kind of task goes through (task add --flow F --size small|large drops the other size's steps)
name: mutation-overfit-guard
PRESET t20-force-sutra-indra (ticket 20 arm on t20-pc plus skills.forced, compact.indra)
Tests that run it: COVERED_BY."""
description: Adds an overfitting guard to evolutionary strategy search. Use this whenever parameters are evolved on the same data used to judge them.
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
1. Hold out the final period from the search.
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
COVERED_BY = ('tests/test_panel.py',)
2. Evolve on the earlier part.
3. Wide reading goes to a subagent (haiku) that returns a card, not the files. Library docs through context7.
def run(a: list, as_json: bool) -> int:
3. Score the final survivor on the held-out period.
4. Tests: `pytest -q`; a failing run comes cut to its evidence with a path to the rest. Do not rerun to see more: grep the file.
_json({k: {"about": v.get("about", ""), "steps": v.get("steps", [])} for k, v in fl.items()})
4. Report the in-sample and held-out gap and number of generations.
5. Task changes: /clear. The state packet brings the work back. No model or effort switch mid-task.
for k, v in fl.items() if not as_json else []:
Parents: mutation-forge (mutate and select) x anneal (accept worse moves) x HONESTY
6. End: three lines (RESULT / FILES / OPEN).
p(f"{k:<16} {len(v.get('steps', [])):>2} steps  {v.get('about', '')}")
Status: Method only: not yet tested on this project.
