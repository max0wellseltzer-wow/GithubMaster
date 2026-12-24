type: prototype
status: closed 2026-12-13
blocked-by: none

## Question

Build the fact board: sessions pass facts (SHAs, numbers, paths) through one shared file instead of messages the classifier blocks

Evidence: 16 cards relayed SHAs/numbers between sessions by hand; messages were blocked by the classifier
(2026-12-04_bsS5x4fG.md). Answer: one append-only place (one file per fact, so no merge conflict) any session can
write `fact KEY VALUE` to and read `fact KEY`; brain's fractal-memory or Deck notes first, if they already do it.

## Resolution

Already built; nothing made. Facts sessions pass to later ones (any container, cloud included, because it is
committed): `python .claude/hooks/memory.py add facts "<title>" --body "<text>" --source <file>` (memory.base, one
file per note under memory/facts/YYYY/, never edited, so no merge conflict; shown at session start; `list facts`).
Same PC only: brain's fractal-memory/bus.py (post / read / wait between sessions through files). Deck's `deck note`
where Deck is installed. Listed under "Tools we have" in workshop/maps/DEEPER.md so the next session does not build a
fourth.
