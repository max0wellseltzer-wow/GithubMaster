---
name: file-digest-cards
description: Short sha-stamped maps ("cards") of the big files sessions Read again and again - DECISIONS.md, PLAN.md, maestro.py, screen.py, settings.json, tests.json - each card listing the file's sections (markdown headings, decision-table id ranges like D1..D5, python def/class, JSON top keys) with their line ranges, so a session reads the card and then only the lines it needs with Read offset/limit. `top` ranks files by reads x size from the transcripts, `build` writes the cards, `check` says OK / STALE / GONE per card. Use this whenever you are about to Read a large file whole (over ~30 KB) that sessions read often, when looking up one decision, plan card or function in a big file, when token use from repeated big reads is the problem, and after a file with a card changed (rebuild it). Not for files that may hold secrets (never carded) or one-off scratch files.
---

# file-digest-cards

## The problem
Measured 2026-10-27 over 14 days of transcripts: maestro.py (337 KB) was Read 70 times, PLAN.md (580 KB) 26 times,
screen.py 30, DECISIONS.md (132 KB) 9. Most of those reads wanted one section. A whole-file Read of DECISIONS.md
is about 33k tokens; its card is 46 lines.

## Procedure
1. `python -I digest_cards.py check` - every card OK? A STALE card's line numbers may be wrong: rebuild first.
2. Open `cards/<path_with_underscores>.md`, find the section, then `Read file_path offset=<start> limit=<end-start+1>`.
3. To refresh: `python -I digest_cards.py top --days 14` shows the costliest files; `build -n 10` (re)writes their
   cards. Build again after a big edit to a carded file.
4. Grep is still better for a single word; the card is for "where is the part about X".

## Proof
`--selftest` 12/12 PASS (headings with ranges, decision-table id ranges, too many headings -> deepest level
dropped with true ranges, JSON keys, python defs, OK/STALE/GONE, secret and scratch paths refused). Live
2026-10-27: 8 cards built, `check` all OK; DECISIONS.md maps as `8-12 rows D1..D5` and so on (before this fix it was
one heading over all 196 lines).

## Limits
Upper-bound token figures in `top` (reads x whole size / 4; a Read with offset/limit costs less). Maps headings,
`| ID |` table rows, top-level python def/class and JSON top keys only - no nested methods. Files under
C:\Users\Max\Private and names with .env/.key/secret/credential/token are never opened. A card is right only
for the sha it shows.
