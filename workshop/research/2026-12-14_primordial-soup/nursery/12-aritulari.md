<!-- rank 12; operator polyploidy (L2); generation 2; parents: skill:mutation-forge x golkaeth x selraosh; roots: deck:commands/doctor.py, idea:Links_anddirectories, piece:assay.flip, piece:conflict.markers, skill:mutation-forge, skill:mutation-overfit-guard; fitness 0.3406 = novelty 0.5 x heredity 0.557 x (0.6 + density 0.464) x (1 + outcross 0.15) -->
# inkard
## The tool (ships with this skill)
"""deck doctor: health check of this Deck: files, strings, flows, tasks, link, hooks, GithubMaster
Install the assay.flip script (assay_flip.py): flips one comparison in a source copy and reports KILLED or SURVIVED.
`mutate_forge.py` - pure stdlib, deterministic, selftest 5/5:
name: mutation-overfit-guard
python <GithubMaster>/loadout/checks/assay/assay.flip/install.py <repo>
r = evolve(x0, fitness, steps=400, sigma=0.3, seed=0, holdout=holdout_fitness)
❯ https://github.com/SenteLabsAI/OpenExecutive.git       C:\SLOPGITREPOS_andOtherpeoplesFormats\second-brain-blank-folder
Copies assay_flip.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
# r = {best, fitness, improved, holdout_fitness, overfit_flag}
Tests that run it: COVERED_BY."""
`python -S -B assay_flip.py --selftest`. Safe to run again.
python mutate_forge.py --selftest
description: Adds an overfitting guard to evolutionary strategy search. Use this whenever parameters are evolved on the same data used to judge them.
Install the conflict-marker check (conflict_markers.py): no merge-conflict marker left in a tracked file.
- **fitness** and **holdout** are functions `vector -> score` (higher is better). Give a holdout whenever the objective is estimated from data, so the guard can fire.
_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json
python <GithubMaster>/loadout/checks/conflict/conflict.markers/install.py <repo>
- **overfit_flag** is True when the best improved the training fitness but did NOT improve the holdout - the signal to stop trusting the result.
1. Hold out the final period from the search.
Copies conflict_markers.py and kits/hookkit.py to .claude/hooks/ and adds one line to config/checks.txt (and
## Why the guard is the point
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
the gate, if it is not there). Stacks on anything. Safe to run again.
