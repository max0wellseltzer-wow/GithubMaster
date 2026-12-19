<!-- rank 9; operator inversion (L2); generation 1; parents: hook:fractal; roots: hook:fractal; fitness 0.3552 = novelty 0.61 x heredity 0.53 x (0.6 + density 0.5) x (1 + outcross 0.0) -->
# fractal
"""The fractal recall: one small card at every scale of a repo, so a question costs a few cards, not files.
python fractal.py build  [repo]            graphify-out/graph.json -> graphify-out/fractal-cards.db
python fractal.py root   [repo]            the repo's card (what a session is shown at start)
python fractal.py open   <id> [repo]       one card: a folder, a group, a file or a symbol
@ <id>  <kind>  <files> files <symbols> syms
Every card has the same shape and the same hard size (CAP bytes), whatever it stands for:
python fractal.py --selftest
python fractal.py hook                     SessionStart hook: prints the root card, rebuilds when stale
python fractal.py exam   <file> [repo] [--part dev|held] [--by find|rank]   where-is questions: how many it answers
python fractal.py rank   "<prompt>" [repo] [--budget TOKENS]   a start map: Aider's repo map (rank_map)
python fractal.py find   "<words>" [repo] [--budget BYTES]   the best cards at every scale at once
= <gist: what is in here, from names and graphify's communities; no model wrote it>
> <child id> <TAB> <weight> <TAB> <child gist>        at most FAN children
~ <other card> <TAB> <relation>x<count>               at most TIES ties, from graphify's edges
A folder with more than FAN children gets groups between it and them (named first..last), so a card never
grows and the depth grows with the logarithm of the repo. Descending costs one card per step. Nothing is
summarised by a model: the cards are rebuilt from graph.json alone, in seconds, whenever it is newer.
A find, open or root on a checkout that has graph.json but no usable cards, or cards older than graph.json, rebuilds
them first, once: the answer never comes from an older graph, and a broken build says why (exit 2) instead of guessing.
CAP, FAN, TIES = 1200, 12, 5          # bytes per card, children per card, ties per card
# The cards live beside the graph they are built from: a repo that allows graphify-out/ at its root needs nothing
# new. A fractal-out/ folder failed Autotrade.3's filing check, and every session there spent turns on it (2026-11-23).
OUT, GRAPH = "graphify-out/fractal-cards.db", "graphify-out/graph.json"
WORD = re.compile(r"[A-Za-z][a-z]+|[A-Z]+(?![a-z])|\d{2,}")
