# Predators: "does GHM already have it?" as a co-evolving population (built 2026-12-15)

`python -B matter.py boil --seed 15 --predators` (run-15-predators.log, matter-15.json, nursery/seed-15/).
24 predators, each a 6-word query looked up in GHM's own 159 pieces (a word index). A child is caught by how much it
resembles the piece the query finds (word-5-gram Jaccard x2, capped at 1) and keeps (1 - 0.7 caught) of its fitness.
Each generation the half that caught least die; 12 new ones are drawn from the words of children that escaped.

| seed 15, 12 generations | best fitness | survivors caught (mean) | caught >= 0.5 |
|---|---|---|---|
| plain | 0.4263 | - | - |
| --predators | 0.4094 | 0.009 | 0 of 160 |

What it found: the predators almost never catch. Novelty is already measured against the whole pantry (GHM included),
so a child that copies a GHM piece is dead before a predator could find it; the predators only shave the best fitness
(-4%) and change which children rank first. A lookup-by-words skeptic adds nothing the novelty term lacks. The kill
judge still found the soup "mostly rediscovers its parents" (FASCINATIONS.md): that rediscovery is in MEANING, which
word-5-grams do not see. A predator that could catch it needs a meaning lookup (graphify query on the child's title),
which costs a process per child: not built.
