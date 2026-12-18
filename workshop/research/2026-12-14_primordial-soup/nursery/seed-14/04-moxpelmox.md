<!-- rank 4; operator inversion (L2); generation 1; parents: deck:remember/fractal.py; roots: deck:remember/fractal.py; fitness 0.3833 = novelty 0.624 x heredity 0.56 x (0.6 + density 0.496) x (1 + outcross 0.0) -->
# fral
"""Graph of graphs: graphify's one flat level of communities, folded again and again until nothing merges.
deck fractal build [REPO|DIR|memory|self|patchwork] [--json]   fold a graph into levels; write .../fractal/
deck fractal loop [REPO]                                       build, then feed Deck's notes to graphify's work
memory and run graphify reflect (LESSONS.md)
deck fractal zoom NAME [--in REPO|DIR|memory|self|patchwork]    NAME at every scale: symbol, its community, theirs, ...
Level 0 is graphify's graph.json. Level 1 is its communities as nodes (graphify's own `community` when the graph
has one), linked by how many links cross between them. Every level above is a Louvain pass over the one below,
so each level is the same kind of thing as the last: a graph whose nodes are graphs.
Every level is written as a graphify-schema graph.json (graphify-out/fractal/level-K.json), so graphify reads
its own output: `graphify explain X --graph .../level-1.json`, `graphify path A B --graph ...`.
REPO or DIR   that folder's graphify-out/graph.json (build it first with `deck graph build REPO`)
memory        Deck's own memory (notes, tasks, decisions, log) written as a graphify graph, then folded
self          graphify's own source: copied to DECK_HOME/fractal/self/, graphed by graphify, then folded
patchwork     every memory store at once, each a patch: Deck's state, every repo's CLAUDE.md and handoff notes,
brain's .fzm packs, ~/.claude memory, config "memory_dirs"; sewn by mentions, repos, shared words
STOP = set("the a an and or of to in on for is it this that with as be by at from not no are was were has have "
"but if then when so do does done can will would should into out up its than also only one two all any "
"each every more most which what who how why where there here they them their we you i me my our".split())
def _out(folder: str) -> str:
return os.path.join(folder, "graphify-out", "fractal")
adj = [defaultdict(float) for _ in range(n)]
"""edges (i, j, w) -> adjacency list of {j: w}; i == j is kept as a self loop."""
def _undirected(n: int, edges) -> list:
# ---------- folding ----------
