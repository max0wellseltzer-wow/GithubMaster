# Handoff: after PR 307 (soup-champion is the default); next is a better default and hyper-condensing

Written 2026-12-13 by session 012R3CndYwzsx4RpLp65gFBp (branch claude/cool-carson-9abvhc, PR 307, ready for review).

## Where it stands
- PR 307 holds the whole round: ledger items 1-26 in `workshop/bench/PROOF.md` ("Round 2026-12-13 ... 24 recorded changes").
- If PR 307 is not merged yet: do not add to its branch; Max merges it. Cut new work from origin/master after.
- soup-champion is everywhereGHM's DEFAULT (Max chose it twice). `soupGHM.py proven soup-champion`: PROVEN, 7 runs, 0.47x bare.
- checkup has 38 checks, 0 faults; `ghm doctor .` ALIVE; VERIFY OK.

## Max's words for what comes next (2026-12-13)
> "Soup-champion has room for improvement though. Very large rooms for improvement. We can hyper condense data,
> take DNA as the inspiration ... Hyper condense the data using a triangle of obsidian files, obsidian folders layout
> systems, or just various files and their data content and folder layout systems if we have nothing to gain from
> obsidian, and last but not least graphify, we are always messing up something with graphify even though its a
> star staple of are whole system. If you improve soup-champion you need to rename it."
> "I am talking mostly about githubmasters data. and githubmasters building infrastructure both. I am actually
> talking about adjacent repos and all things GHM actually."

## Your jobs, in order
1. Bench the challengers (guesses already kept in `workshop/bench/soup.txt`), 3 rounds:
   `python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/headroom-task/headroom-exam.toml --model haiku --arm helix --arm helix-recipes --arm soup-champion`
   It stopped last time at the plan guard (seven_day 70%); do not override the guard. Then `soupGHM.py calibrate`, `proven helix`.
   A winner gets its own name and becomes the default only with Max's yes (renames in `config/renames.txt`).
2. Hyper-condense GHM, its build infrastructure and the adjacent repos (brain, deck). Extend, never remake:
   `loadout/kits/find/fractal/fractal.base/fractal.py` (byte copy `.claude/hooks/fractal.py`; layout cards now cover
   files the graph misses) and brain's `fractal-memory/fz.py` packs. Measured, not built: one cross-repo root card;
   layout cards ranked below graph cards (held-out where-is test 11/12 before and after; one answer was pushed out);
   graph.json is 26.9 MB for 35.8 MB of live text, the biggest thing to shrink. Prove each step on the held-out test.
3. Graphify gaps: graph_fresh should say one line when it skips a needed rebuild; checkup should flag a drive-letter
   path in .mcp.json, and graph_fresh copies that differ between GithubMaster and brain.
