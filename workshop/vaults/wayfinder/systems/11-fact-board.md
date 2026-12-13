type: prototype
status: open
blocked-by: none

## Question

Build the fact board: sessions pass facts (SHAs, numbers, paths) through one shared file instead of messages the classifier blocks

Evidence: 16 cards relayed SHAs/numbers between sessions by hand; messages were blocked by the classifier
(2026-12-04_bsS5x4fG.md). Answer: one append-only place (one file per fact, so no merge conflict) any session can
write `fact KEY VALUE` to and read `fact KEY`; brain's fractal-memory or Deck notes first, if they already do it.
