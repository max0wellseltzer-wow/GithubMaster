# Plan: put what we learned to work, through the EVO protocol

## Context
Max: "make everything we have learned fully creatively applied in the most useful ways, using your favorite prompts, harnesses and documents in our files."

The main finding: we build far more than we run.
- EVO is already code: `protocols/EVO_protocol_v0_1.md`, `tv-tests/harness/evolve.py`, `tv-forge/forge/campaign.py` (D104). But `tv-forge/UNVERIFIED.md` says nothing has run on real data, and I found no campaign or lesson records in `shared/` or `tv-forge/data`.
- The token study cost about $177 and returned $6-11 in measured savings.
- The soup kept 39 of 50 ideas, and 308 ideas in `brain/ideas/` are not in the plan.

So the most useful move is to run what exists, and let results kill things. No new engines.

## My picks, and the job each does
| Pick | Job |
|---|---|
| EVO §3 honest-fitness contract | The rule for all four runs below |
| `forge/campaign.py`, `harness/evolve.py`, `red_team` | Run 1, unchanged |
| `harness/predicate.py` | Every verdict is computed, never typed |
| Crucible Protocol, phases 0-1 | Recheck every number a run relies on first |
| `plans/what_survives_2026-10-30/IX_HOW_TO_KILL.md` | Each run states what would end it, up front |
| Soup plan: "Deciding governs generating" | Run 3 decides ideas and makes none |
| `edge-adversary`, `numbers-auditor` | Attack any good result before Max sees it |
| `model-confidence-set/mcs.py` (row 24) | Run 2's winner set |

## The four runs, most useful first

### Run 1. First real EVO-STRAT campaign (EVO §4)
- Genes: engine, gate, exit and sizing, as §4 lists them. Universe: BTC and ETH weekly. Holdout: last 3 years, sealed. Budget: 200 genomes.
- Before registering, confirm the data really is about 13 years. If not, say so and use what is there; a too-short holdout reads UNDERPOWERED, not REFUTED.
- Noise campaign runs first; if noise wins, the campaign is refused and the gate gets fixed.
- A survivor is a hypothesis and a CONFIRM card draft, never a trade (D104). Nothing touches paper or live money.
- Kill: a noise win that a fixed gate can't stop ends the campaign path until Max decides.

### Run 2. EVO on our own settings (the token findings)
- Treat bench arms as genomes, using queue4's results (rows 22-24). Its null pair gives the noise floor; `mcs.py` gives the winner set.
- Death: anything inside the noise floor is not a saving. Sex: cross the survivors with the untested R1, R3, R4 and R5 arms. Mutation counts only if it beats a blind change of the same size.
- Winners go live only if no task is lost. First, row 51: why starts are now 33-44k tokens, since that may beat every arm.
- Cap: $25 list for the whole run, on top of queue4.
- Then stop the token study (its own finding), apart from dated rows 37, 38 and row 16.

### Run 3. EVO-IDEA: decide the backlog
- Population: the 39 kept soup ideas, the 308 unmined ideas, the 9 corpus findings.
- Fitness: information per unit of compute, on cheap Sonnet judges (D199), blind, through the soup's existing `gate2/`.
- Top 10 become plan cards from GT514. The rest get a written reason, marked 🛑 where dropped; nothing is deleted.
- The soup's generators stay off: its `STOP` file holds until Max says otherwise. This only judges what exists.
- Corpus findings are reported to Max only; his originals are not edited.

### Run 4. EVO-CODE: attack our own gates
- Run the noise world and planted bugs against the gates Run 1 relied on.
- Fitness: catch rate on held-out planted bugs. Each cheat that slips through becomes a fix plus a test.
- Scope: only those gates, not the whole codebase.

## Permanent exchange (EVO's "sex")
- Each result is written once as a lesson by `forge/lessons.py`, or in `brain/savings/` for token results, with its kill condition.
- Max's words go in verbatim through `python plans/plans_in_use.py intake EVO_APPLY`, then cards in `plans/PLAN.md` (no rival plan file).

## Order and limits
1. Finish queue4, then row 26 (check_all). One heavy job at a time, through `tools/heavy_lock.py`.
2. Row 21 still needs Max to run `row21.sh`. The closing rows (27-30) stay last.
3. Runs go 2, 1, 4, 3: Run 2 uses queue4's results as they land, and Run 4 needs Run 1's gates. Run 3 is cheap, and can go earlier if memory allows.
4. Total model spend for runs 1, 3 and 4: at most $40 list, about 3% of a week (EST; campaigns themselves use no model). I stop and report if a run would pass its cap. The week was already projected over its limit on 11-01, so runs wait if it's still close.
5. Scheduled tasks stay off until 11-09, as Max set.

## Files
- Reused unchanged: `tv-forge/forge/campaign.py`, `lessons.py`, `tv-tests/harness/evolve.py`, `predicate.py`, `skill-library/model-confidence-set/mcs.py`, `brain/library/lean-study/pipeline/bench.py`.
- Likely changed: a campaign spec file for Run 1, new arms in bench's config, `plans/PLAN.md` (new cards), `plans/MAX_EVO_APPLY_<date>.md` (new), `brain/ideas/2026-11-01_remaining.md`, `tv-forge/UNVERIFIED.md`.
- Gate fixes from Run 4 go through each project's normal check and landing.

## Verification
- Run 1: the chain shows the spec before any result; the noise result comes first; the verdict comes from `predicate.py`; `edge-adversary` reads any KEEP.
- Run 2: the rerun of the winning arm passes every task; `first_request.py` shows the change in a fresh session.
- Run 3: each idea has one recorded decision, and `python plans/card_audit.py` accepts the new cards.
- Run 4: each fix has a test that fails without it.
- Reports with numbers go through `numbers-auditor`; one #41 post per job.

## What this will not do
It can't produce an edge the data doesn't hold. "Nothing survived" is a real and likely result of Run 1, and I'll report it as one.
