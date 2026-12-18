<!-- rank 38; operator polyploidy (L2); generation 1; parents: skill:mutation-forge x idea:12-9 x deck:commands/quorum.py; roots: deck:commands/quorum.py, idea:12-9, skill:mutation-forge; fitness 0.2594 = novelty 0.563 x heredity 0.39 x (0.6 + density 0.426) x (1 + outcross 0.15) -->
# fom
## The tool (ships with this skill)
Be concise and minimize character usage
"""deck quorum: Max: N sessions failing the same string since its last pass pull the andon
`mutate_forge.py` - pure stdlib, deterministic, selftest 5/5:
Minimize trying to help based on poorly thought out assumptions. Either make no assumption what so ever or think/feel/imagine carefully when you do. This is a demand not a request
Tests that run it: COVERED_BY."""
r = evolve(x0, fitness, steps=400, sigma=0.3, seed=0, holdout=holdout_fitness)
PLEASE PLEASE help things flow by doing no unrequested tasks based on assumption along. thank you.
_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json
# r = {best, fitness, improved, holdout_fitness, overfit_flag}
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
python mutate_forge.py --selftest
COVERED_BY = ('tests/test_xbreed7.py',)
- **fitness** and **holdout** are functions `vector -> score` (higher is better). Give a holdout whenever the objective is estimated from data, so the guard can fire.
msg = "quorum sensing off"
- **overfit_flag** is True when the best improved the training fitness but did NOT improve the holdout - the signal to stop trusting the result.
cfg["quorum"] = max(2, int(a[0]))
## Why the guard is the point
msg = f"quorum {cfg['quorum']}: that many sessions failing one string pulls the andon"
