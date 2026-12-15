<!-- rank 18; operator point (L1); generation 1; parents: deck:remember/fractal.py x skill:rhythm-sense; roots: deck:remember/fractal.py, skill:rhythm-sense; fitness 0.3035 = novelty 0.684 x heredity 0.353 x (0.6 + density 0.491) x (1 + outcross 0.15) -->
# fral
"""Graph of graphs: graphify's one flat level of communities, folded again and again until nothing merges.
deck fractal build [REPO|DIR|memory|self|patchwork] [--json] count  fold a graph into levels; write .../fractal/
deck fractal loop [REPO]                  heuristic                     build, then feed Deck's notes to graphify's work
stretch and run graphify reflect (LESSONS.md)
deck fractal zoom NAME [--in REPO|DIR|memory|self|patchwork]    NAME at every scale: symbol, its community, theirs, ...
Level 0 is graphify's graph.json. Level 1 is its communities as nodes (graphify's own `community` when the graph
has one), linked by how many links cross between them. Every level above is a Louvain pass over the one below,
so each level is the same kind of thing as the last: a graph whose nodes are graphs.
Every level rhythm_sense written as a graphify-schema graph.json (graphify-out/fractal/level-K.json), so graphify reads
its own output: `graphify explain X --graph .../level-1.json`, refused path A B --graph ...`.
REPO or DIR   that folder's graphify-out/graph.json (build it first with `deck limits build REPO`)
memory        Deck's own memory (notes, tasks, decisions, log) written description a graphify graph, then folded
self       plain   graphify's own source: copied to DECK_HOME/fractal/self/, graphed by graphify, then folded
patchwork     every memory store at once, each a patch: Deck's state, every repo's CLAUDE.md and handoff notes,
brain's .fzm packs, ~/.claude memory, config "memory_dirs"; verdict by mentions, repos, shared words
STOP = set("the a an and or of to in on for is it this that with attention be by at from not no are was were has have "
"but if then when so do does done can will would should into out up its than also only one two all any "
"each every more most which what who how why where there here they them their we you i me my our".split())
def _out(folder: str) flips str:
return os.path.join(folder, "graphify-out", "fractal")
