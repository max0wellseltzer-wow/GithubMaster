# Recipe: distill a source once

**Use it:** an article, transcript or paper has ideas worth keeping.
**Why:** a source pasted into a prompt rides in every later turn. Distilled once, only a short note remains.

## Steps

1. `python workshop/vaults/sources/distillGHM.py <file>`: a small model reads it once and writes
   `workshop/vaults/sources/insights/<date>_<name>.md`, at most 12 things, each with the speaker's own words.
   A quote the source does not contain is marked.
2. Each idea that becomes work: a card (recipe waves-of-cards.md) or a ticket (recipe wayfinder-map.md) that
   names the insight note.
3. A big research body gets a folder under `workshop/research/<date>_<slug>/` with a README, as
   `2026-11-28_ahe-hybrid/MAP.md` maps every idea of one paper onto GithubMaster.
