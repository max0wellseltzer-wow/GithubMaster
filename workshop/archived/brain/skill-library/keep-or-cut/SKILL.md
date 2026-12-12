---
name: keep-or-cut
description: One list with one verdict per skill, plugin, MCP server, plugin cache folder and branch - a hybrid of clutter-price (tokens a day it costs to keep, and whether it was used), pulse-census (skills that name it, branch age, merged or not), plugin-census (used, failing, orphan or stale cache) and cost-myth-test (the saved "skills cost no tokens" verdict) - KEEP, CHEAP, CUT?, FIX or NOT-OURS, with the reason. Use this whenever Max or a session asks what to cut, clean up, retire, uninstall or archive, says "that's clutter" or "it costs nothing", before skill-retire, a plugin uninstall or a branch cleanup, and when the skill listing or the MCP failure count grows. Reports candidates only; never removes, disables or deletes. Pairs with clutter-price, plugin-census, pulse-census, skill-retire, action-licence.
---

# keep-or-cut

## The problem
Four skills each answer part of "should this stay": what it costs, whether it is used, whether anything
depends on it, whether it is broken. Asked one at a time, a failing server reads as "unused, cut it" and a
pricey skill eleven others name reads as clutter.

## Procedure
1. `python -I keep_or_cut.py --days 14` (about 3 minutes: the four scripts run one after another).
   `--only skill|plugin|mcp|cache|branch` for one kind, `--all` to show the CHEAP rows too.
2. CUT? rows are candidates for Max, each with its reason. FIX rows are broken, not unwanted: never switch an
   MCP server or plugin off without his words (CLAUDE.md). Branches: archive/<branch> tag first, and only
   branches on a list he approved.
3. Before acting on any row, `action-licence "<the cut>"` for his approval.

## Proof
`--selftest` 14/14 PASS (price, pulse and branch lines parsed; used -> KEEP, pricey local with no dependents ->
CUT?, pricey built-in -> NOT-OURS, pricey with dependents -> KEEP, cheap -> CHEAP, failing server -> FIX not
CUT, orphan cache -> CUT?, off but listed -> FIX, merged branch -> CUT?, CUT? sorts first, siblings present).
Live 2026-10-27, 14 days: 1,275 items - CUT? 3, FIX 22, NOT-OURS 15, KEEP 72, CHEAP 1,163. CUT?: the orphan
caches science-superpowers 0.1.0 and typesafe 0.5.7, and ruflo-console 0.49.3 beside the installed 0.49.2.
FIX: ruflo-core's server (22 CONNECT_TIMEOUT), 17 connector servers in no local config (vanguard-advisor-tools
70 ENDPOINT_NOT_FOUND), four ruflo plugins set off whose skills are still listed. escape-proof (~2,895 tok/day)
and numbers-pass (~2,608) are pricey and unused as skills but 11 and 52 skills name them: KEEP, try name-only.

## Limits
Inherits each part's limits: listing tokens are chars/4; "used" is a Skill call or a SKILL.md read, so a
skill run through a hook looks unused; dependents are counted only for skills never used in the window.
Branches of one repo per run (`--repo`). A verdict is a reason to ask, not a licence to cut.
