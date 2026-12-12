---
name: ouroboros
description: Builds a dependency graph from a text, plan or code and finds circular loops (strongly connected components) and self-referential definitions. Use this whenever Max writes a plan or a rule set and suspects that something depends on itself. Pairs with topo-sort, scorched-earth, rule-conflict and pov-core.
---

# ouroboros

An **around** lens: it reads a subject as a graph of "X depends on Y" edges and looks for the snake eating its tail. Tarjan's strongly connected components give every loop of 2+ nodes and every self-edge. Nothing inside a loop can go first. It also flags self-definitions, where the defined word reappears in its own definition.

## The tool (ships with this skill)

`ouroboros.py` - pure stdlib on pov-core, selftest 7/7. Reads `code` (function call graph: recursion and mutual recursion), `plan` ("after step N", "needs step N", "before step N") and `text` (requires / depends on / needs / waits for / uses / relies on, and before / enables / feeds / unlocks, reversed).

```
python ouroboros.py plan.md
python ouroboros.py tool.py
python ouroboros.py --selftest
```
```
from ouroboros import apply, scc, text_edges   # scc({node: {deps}}) -> components
```
Example: `[ouroboros] (text) 1 loop(s) and 0 self-definition(s) in a 3-node dependency graph; largest loop 3 node(s)`

## Uses and limits

- Use it on a plan, a rule set or a pipeline description before running it in order. topo-sort then orders whatever is loop-free.
- Text nodes are the head content word on each side of a relation phrase. Long noun phrases and pronouns ("it needs that") collapse or miss, so a text loop needs checking by eye.
- Code edges cover direct calls to functions defined in the same file only. Methods, imports and dynamic calls are invisible.
