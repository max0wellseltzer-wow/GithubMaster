# What this folder is for

Maps being charted with the wayfinder skill: one folder per map. Made on Max's word, 2026-11-22: "you need to
start putting maps where they belong in a folder of your choosing in githubmaster". It sits under
`workshop/vaults/`, where GithubMaster keeps its pages. Nothing here is read at session
start and nothing is wired to it.

A map folder holds `MAP.md`, the index, and one file per ticket, `NN-<slug>.md`. A ticket file starts with
three lines, `type:` (research, prototype, grilling or task), `status:` (open, claimed by <who>, closed) and
`blocked-by:` (ticket numbers, or none), then `## Question`. When it closes, the answer goes under
`## Resolution` in the ticket and one line goes in the map's Decisions so far. The frontier is every open,
unclaimed ticket whose blockers are all closed.

A finished map leaves this folder for the downloadable GithubMaster, beside the preset it led to (Max,
2026-11-22). `workshop/maps/` is a different thing: the generated page of every piece.

Make a map, its tickets and see its frontier with `python -B workshop/build/makeGHM.py map|ticket|frontier|close`
(recipe: `workshop/build/recipes/wayfinder-map.md`).

| Map | Ends at |
|---|---|
| `first-whole-preset/` | the spec of one whole workflow preset, with the usage it saves measured |
| `neural-lace/` | a lace of strands that take recurring model work out of sessions, each kept on a measured saving net of its rent |
| `neural-lace/` | a lace of proven strands that take recurring model work out of Claude sessions, each merged on measured savings net of its rent |
| `systems/` | every routine sessions repeat by hand runs as code with a small model only at judgment points, each kept only with a bench number |
| `lawbook/` | a lawbook of falsifiable, fitted laws of agent work, each one an equation with a kill test, a forecast score and a price calculator, read by scientists, sessions and buyers |
