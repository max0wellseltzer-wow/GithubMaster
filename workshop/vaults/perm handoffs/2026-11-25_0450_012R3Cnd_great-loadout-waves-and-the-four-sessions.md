# Handoff 2026-11-25 04:50, session 012R3Cnd (second run): great loadout waves 1-4, and the four sessions

Read this, then `workshop/vaults/wayfinder/first-whole-preset/22-the-great-loadout.md` (the ledger of this work).
The mission is still the 2026-11-24_2230 handoff's (the great loadout); Max's goal: long projects cut by more than 50%.

## Where things stand (all pushed; PR 18 open, brain PR 7 merged)
- brain: `skills-extras/found/` catalogue of 8,418 found skills (never installed), `librarian/find.py` searches ours
  + found; `mechanism.py` sort is weak (9/40 vs a blind scorer): pick candidates with it, never verdicts.
- GithubMaster (PR 18): `graphify.cloud` (graphify MCP live in cloud, local scope), `budget.fresh` (ski-rental
  fresh-start hook), ticket 22 + `22-loadout/` (levers.tsv 483 levers, split.py replay, mine-1..3.md: ~330 of Max's
  files mined), the environment's setup script installs `graphifyy[mcp]` and runs graphify.cloud.

## What the numbers say (measured, after three skeptic sessions corrected me)
| Lever | Result |
|---|---|
| lamp (one CLAUDE.md line + find.py over ours + found), haiku 5 v 5 | -32% median; 60 installed +21% |
| ask the graph vs grep, 10 lookups | -65% chars; grep wins only on rare names |
| fixed prefix | cloud chat 82k tokens, `claude -p` 36k, helpers 51-55k; 29% of this session's cost; ~32k is the remote-session tool schemas (platform-set) |
| helpers | 39% of this session's spend |
| fresh start (split.py, real tier 2x writes) | ski rule -9% lead, -5% with helpers; + a 46k smaller start -20% |

## Rules learned here (follow them)
- Fewer, smaller helpers: each costs ~50k before reading anything. One blocking command, a 10-line report.
- Heavy runs in `claude -p` (starts 46k smaller than a cloud chat). Bench 5 v 5 (E0). Price at the real cache tier.
- Every claim gets a skeptic (a separate session told to refute) before it is logged as a result.
- When `budget.fresh` speaks, write the handoff and start fresh.
- Max asks to be asked before plans, rules or memories are saved as documents; work results go in tickets.

## The four sessions started from here (one ticket each, `22-<id>.md`, own branch, draft PR)
1. race: long task, 5 v 5, lean-long vs lean-long + budget.fresh honoured (a fresh session with handoff when told).
2. levers: the untested levers of `22-loadout/levers.tsv` most likely to move cost (compaction, thinking/effort,
   cache TTL, subagent model): one bench row each, 5 v 5 on the ones that move.
3. deep mine: the ~1,350 protocol files and 2,552 skills not yet read: every mechanism that cuts tokens in long
   projects, deduped against mine-1..3.md, top 10 built as pieces or cut.
4. cards: ticket 19's unbuilt cards, in waves, each proven on real data or cut.

## Waiting on Max
Merge PR 18 (the cloud setup script needs `graphify.cloud` on master). Exa needs credits; Parallel Search and Lacuna
are not connected. A stray untracked `22-loadout/.claude/fresh-start.said` is hidden in this clone's exclude.

## Standing orders for all four sessions (Max's GOAL-DRIFT DETECTOR, CORPUS TRIAGE harness + SPARK, MATH
## DISCOVERY SPARK, crossbred onto usage work at his ask, 2026-11-25)
1. GOAL ANCHOR, verbatim at the top of your ticket: "Cut a long multi-session project's billed tokens by more than
   50% against bare, with answers still right, proven 5 v 5." Every check refers to this sentence.
2. TAG every turn OBJECT (a bench run, a piece proven, a verdict) or META (tables, plans, maps). Three META in a
   row, or a ratio under 1:4: stop and say so in the ticket; continue only with a reason and a turn limit.
   This session ran heavy META; the race is session 1 for that reason. Prefer the thing that can be wrong.
3. GATE 1, TRUE: the cheapest run that could kill a lever before any that could confirm it; a piece's own
   numbers are hypotheses; a load-bearing result gets a second route (a skeptic session told to refute).
4. GATE 2, NEW: before "new" or "never tested", search the mechanism's standard name (ski rental, repo map,
   prompt caching, LLMLingua...) and search this repo itself (tickets, levers.tsv, mine-1..3.md).
5. ORDER by leverage: the foundations first (fixed prefix, helper count, session length: they move every other
   number), cheap deciders second, the flashy lever last.
6. FIVE BINS, all counts every report: SAVES-NEW / SAVES-KNOWN (already a piece) / COSTS / UNMEASURABLE-AS-
   STATED / OPEN-WITH-DECIDER. No rescue edits: a lever that costs as stated is COSTS; a repaired one is filed
   apart, labelled, its failure kept beside it. Agreement between two of our own tickets is not verification.
7. CLOSE with the single point of failure (the meter: list-price weights, cache tier 5m vs 1h, read 0.1 vs 0.05,
   helpers counted) stressed under three weightings, the missing-pieces list, and the one next decider.
8. ANTI-GAMING: these orders are META. One tag a turn, a five-line ledger; never build drift machinery.

## Loadout per session (Max's LOADOUT CARD: at most three law files; project state a separate file, not law)
Law files live in brain (`protocols/harnesses/`); this handoff is the project state, never law.
| Session | Law files (max 3) |
|---|---|
| race, levers, cards | `start/kernel.md` + `discover/usage-discovery.md` + `stay-on-goal/goal-drift-detector.md` |
| deep mine (auditing an existing corpus) | `start/kernel.md` + `audit/corpus-triage.md` + `stay-on-goal/goal-drift-detector.md` |
Precedence (the card's): KERNEL Layer 0 arbitrates; behaviour questions KERNEL, method questions the harness;
gates beat steering; the five-bin tallies are the deliverable, not apparatus.
KERNEL orders this session broke, so watch them: 4 the ASIDE RULE (my two wrong numbers, "a third" for 29% and
-13% for -9%, were both side remarks), 5 PRECISION HONESTY (5 runs a side certify about two digits, no more),
7 VERIFY THE VERIFIER (split.py and every new meter run on a known answer first), 12 the FINAL SWEEP (a separate
read for numbers not from a script, counts done in prose, precision beyond its gate) before any report.
