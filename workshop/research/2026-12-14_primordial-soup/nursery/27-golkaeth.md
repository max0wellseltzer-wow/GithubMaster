<!-- rank 27; operator polyploidy (L2); generation 1; parents: deck:commands/doctor.py x skill:mutation-overfit-guard x idea:Links_anddirectories; roots: deck:commands/doctor.py, idea:Links_anddirectories, skill:mutation-overfit-guard; fitness 0.2912 = novelty 0.346 x heredity 0.745 x (0.6 + density 0.383) x (1 + outcross 0.15) -->
# guaries
"""deck doctor: health check of this Deck: files, strings, flows, tasks, link, hooks, GithubMaster
name: mutation-overfit-guard
❯ https://github.com/SenteLabsAI/OpenExecutive.git       C:\SLOPGITREPOS_andOtherpeoplesFormats\second-brain-blank-folder
Tests that run it: COVERED_BY."""
description: Adds an overfitting guard to evolutionary strategy search. Use this whenever parameters are evolved on the same data used to judge them.
_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json
1. Hold out the final period from the search.
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
2. Evolve on the earlier part.
COVERED_BY = ('tests/test_xbreed.py', 'tests/test_xbreed3.py')
3. Score the final survivor on the held-out period.
rows = dr.checks(link=not _bool(a, "--no-link"))
4. Report the in-sample and held-out gap and number of generations.
if not _bool(a, "--no-ghm"):
Parents: mutation-forge (mutate and select) x anneal (accept worse moves) x HONESTY
_json([{"level": l, "what": w, "fix": f} for l, w, f in rows])
Status: Method only: not yet tested on this project.
