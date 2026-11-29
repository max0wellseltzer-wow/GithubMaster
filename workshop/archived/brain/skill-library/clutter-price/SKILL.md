---
name: clutter-price
description: Put a price on keeping a skill, a branch or a file before anyone calls it free or calls it clutter - skill = its own line in the newest session-start listing (chars/4) x session starts per day, against Skill calls and SKILL.md reads in the window; branch = commits not on origin/main (what cutting would lose), age, transcript mentions; file = tokens per read x Read calls. Verdicts KEEP, CHEAP, PRICEY (unused, 1,000+ tokens a day), AT-RISK (a branch with unmerged commits). Use this whenever Max or a session says "it costs nothing to keep", "that's clutter", "should we cut/retire/delete X", before skill-retire or a branch cleanup, when the skill listing grows, and when a big file keeps getting re-read. Reports candidates; never removes anything. Pairs with cost-myth-test, pulse-census, plugin-census, skill-retire and listing.py.
---

# clutter-price

## The problem
"Keep it, it's free" and "cut it, it's clutter" are both guesses. A skill costs listing tokens at every session
start whether or not it is used; a branch costs nothing to keep but may hold work main does not have; a big
file costs its full size every time a session re-reads it.

## Procedure
1. `python -I price.py --all-skills --days 14 [--top 25]` (about a minute: one pass over the transcripts).
   PRICEY lines marked "not in ~/.claude/skills" are built-in or plugin skills: not cut here.
2. Price named targets: `--skill NAME`, `--branch C:/Autotrade:feat/x`, `--file C:/Autotrade/DECISIONS.md`
   (any mix, each repeatable).
3. Give Max the PRICEY and AT-RISK rows as candidates. A PRICEY skill can often be made `name-only` in the
   listing (listing.py) instead of being removed; cutting or deleting is his call (branch deletes follow the
   archive rule in CLAUDE.md).

## Proof
`--selftest` 9/9 PASS (two initial listings counted, called skill -> KEEP with date, tokens from the skill's
own line, unused short skill -> CHEAP, unlisted skill costs 0, read file -> KEEP with tokens spent, branch
mention counted, SKILL.md read counts as use, unused skill listed often -> PRICEY). Live 2026-10-27, 14 days:
180 session starts (12.9 a day), 1,231 listed skills: KEEP 64, CHEAP 1,150, PRICEY 17. Only 2 of the 17 are
local: escape-proof (~2,848 tok/day) and numbers-pass (~2,565 tok/day); the other 15 are built-in or plugin
skills (dataviz, code-review, the anthropic-skills set). C:/Autotrade/DECISIONS.md: 33,801 tokens per read,
9 reads = ~304,209 tokens in the window.

## Limits
Listing tokens are chars/4 of the newest listing, not a tokenizer count; the listing cap (see cost-myth-test)
means a cut name-only skill frees only its few tokens. "Used" means a Skill call or a Read of its SKILL.md;
a skill that works through a hook or a script run directly (escape-proof's escape_check.py) looks unused here.
Session starts include headless `claude -p` runs. Branch mentions are plain substring hits, so a short name
like `main` counts every line that contains it.
