# Deck x GHM cross-pollination (2026-12-18)

Max: "a very elaborate cross pollination session with deck and GHM, using 100 skills" from the skill libraries,
with /primordial-soup, /librarian, /skill-shelf and /skill-maestro, run under Max's cross-pollination protocol
(uploaded: hubs, verdict nodes, frontier leaves; build priority = load x gap; a standalone verify).

Proof: `python -B verify_graft.py` (ALL PASSED, 2026-12-18; Deck and brain beside GHM).

## What was done

1. **Survey.** Three readers listed Deck's techniques: ~330 across `deck/commands` (250 files) and the subsystems
   (lace, remember, handoff, sessions, fix, see, run, brace, step).
2. **Soup.** `matter.py boil --seed 1218 --hybrid --predators` with Deck and brain beside GHM: 657 organisms
   (Deck 441, GHM 161, brain 55), 160 survivors (`../2026-12-14_primordial-soup/nursery/seed-1218/`). The children
   checked against the graph restate their parents: #8 (deck screen x guard.rmroot) is `guard.injection`; #3 (deck
   ledger x spark-telephoto) is Deck's ledger, already in GHM's bench row shape. Same lesson as FASCINATIONS.md.
3. **Maestro triage.** `maestro.py score` on the task picked from the 39 installed skills (librarian, code-review,
   brittle-test-audit; meaning model off). The library itself (brain, ~4,800 skills) was reached through the
   librarian instead.
4. **100 skills.** 45 by `librarian/find.py` (two per Deck technique, 25 technique queries, off-topic hits dropped)
   and 55 drawn at random (seed 1218; vendor `-automation` and `-api` wrappers left out). Five readers applied each
   skill's own move to Deck x GHM and checked GHM for the graft: `LEDGER.jsonl`.
5. **Map.** `graft_map.py` runs the protocol on the ledger: `MAP.md`.
6. **Build.** The two strongest hubs GHM lacked:
   - `workshop/bench/triGHM.py` (deck/tri.py, load 7): the bench ledger through Deck's three-way test. Calls Deck,
     copies nothing.
   - `loadout/guards/guard/guard.fence` (deck/handoff/fence.py, load 3): before an edit removes lines, one line
     naming the commit that added them.

## Findings

- **The ledger:** 13 NEW grafts, 73 NEAR an existing piece, 14 DUD. GHM already holds most of what Deck does:
  73 of 100 grafts land beside an existing piece.
- **Priming, corrected.** The librarian picks were found with this session's words for Deck's techniques, so
  their convergence partly echoes the query (the protocol's false-B14-hub lesson). The map counts `unprimed`
  edges (random draws) apart. A reader's report made the ratchet look like a 3-skill hub; on the ledger, one of
  the three points at deck/fix/harmony.py, and fix/ratchet.py has load 2 (skill 41, found by the word "ratchet",
  and one random draw), so it is not a hub.
- **The real hub:** deck/tri.py, reached by 7 skills, 4 of them random (a quality engineer, a manufacturing
  engineer, advanced-evaluation, loomwright).
- **triGHM on 10,985 bench rows**, within cell (model | sheet | question), mean / rank / A/A floor:
  - x-apex, lean-bone, lean-long, z-fuse and spark-long beat bare on cost, turns and RIGHT, all three ways agreeing.
  - **solo-recall is WORSE than bare on RIGHT** (0.78 vs 0.92, three ways; 9 runs against 49).
  - sure-quality: cost and RIGHT are NOISE; only turns splits.
  - lean-deep: RIGHT better (0.99 vs 0.78); cost and turns are NOISE.
  - The floor here is the control's own repeats; usage.txt has no null-twin arm (Deck calls this the weaker floor).
- **Hub 3, deck/lace/laws.py** (load 4, unprimed 3): built as `loadout/checks/claims/claims.laws`. Deck's own
  `deck lace laws` found no rule in GHM's CLAUDE.md, because it does not know the "Done when `CMD` prints `X`"
  phrasing. config/checks.txt has no verifyGHM either, so GHM's done-rule was only told. claims.laws is a Stop
  hook that reads both phrasings. When the session edited files and no run of the rule's script after the last
  edit printed X, it sends the session back once. Unlike Deck's, it never runs the command, because verifyGHM
  takes minutes.
- **Next by priority** (MAP.md): sham.py, facts.py and spine.py. These three are VERDICT nodes: extend
  mutation-plants, memory-decay and state-packet rather than build anew.
