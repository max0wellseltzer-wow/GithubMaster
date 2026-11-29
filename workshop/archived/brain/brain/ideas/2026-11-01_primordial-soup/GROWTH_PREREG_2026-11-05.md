# Preregistration: growing the Primordial Soup 4x in size and 8x in novelty (2026-11-05)

Max, 2026-11-05: "the primordial soup is becoming 4 times bigger and 8 times more novel due to the work you and the
imaginary team of humans assigned to you".

Written before any new ingredient, reactor or candidate exists. Sealed by the prereg-clerk agent (hash and timestamp
under `agent-reports/prereg/`) before the live run. The soup is `brain/ideas/2026-11-01_primordial-soup/`; its
engine is `forge2.py`, its living-judge front end is `living.py` (D203: only a living Claude judges).

## What is measured, and how

One script measures everything: `soup_meter.py` in the soup folder. It writes each measurement as one line to
`METER.jsonl` with a timestamp, so before and after are both on disk.

**SIZE of the soup** = the count of ingredients the engine can draw a cell from:
objects with a fact sheet (`facts.json` plus `soup2/objects2.json`) + deck rows (every deck `forge2.decks()`
returns, old decks and new) + reactor instructions (`forge2.INSTR` keys).

Baseline, measured 2026-11-05 before any change: objects 249, deck rows 759 (reg 400, lenses 100, mech 79, gaps 60,
wish 45, ops 25, web 50), reactors 30. **Total 1,038.**

Pass: size >= **4,152** (4 x 1,038). Every counted ingredient must be real: an object path that exists in this
checkout (or existed on Max's PC when `facts.json` was built), a deck row quoting a real line of a real file, a
reactor naming a real file or method in this repo or the register.

**NOVELTY**, three measures. All three are reported. The 8x claim is made only on N1.

- **N1 reactions** = distinct reactor instructions in `forge2.INSTR` after a dedupe (no two instructions may share
  the same source file and the same operating verb; the register's family rows count once). Baseline **30**.
  Pass: >= **240** (8 x 30).
- **N2 reactions fired** = distinct reactor names with a decided row in `ledger.jsonl`. Baseline **27**.
  Prediction: >= 50 after the live run. No multiplier claimed.
- **N3 output distance** = for the live run's candidates, the finder's nearest-library score (`near_score` in the
  batch files; NEAR = 48.4 marks "close to an existing skill"). Reported: mean, median, share under NEAR.
  Compared against the kept population's own nearest-neighbour score (each kept soup skill ranked against the
  library with itself excluded, computed by `soup_meter.py` before the run). Prediction, charged as a favorite: the
  live run's mean near_score is below the kept population's mean (p = 0.6). No multiplier claimed.

## The live run: the one look

- Candidates: at least 60, written by writers in isolation: one subagent per batch, seeing only its cells and the
  named object files, never another writer's output or any verdict. Cells are drawn from the enlarged soup with the
  recipe recorded in `shuffle.json` and in the batch file.
- Verify: every candidate's commands run under `verify.py`'s read-only allowlist before anyone reads the skill.
- Judge: one living Claude, this session, reading every candidate in the conversation (D203). No subagent, script
  or API call decides. Verdicts are applied with `living.py rule`, in batch order, each batch judged once.
  Born:decided stays 1:1.
- Keep rule, as `living.py` and the pilot define it: KEEP = useful to Max or fascinating to us, not the same job as
  a shown match, and its commands ran (PASS or EMPTY), or the skill says why they cannot run in this checkout.
- Number of looks: one. If the run is repeated for any reason, the first run's verdicts stand and the repeat is
  reported as a second look.

## What would make the claims false

- Size: fewer than 4,152 real ingredients, or an adversary's random sample of 40 ingredients finds more than 4
  that are duplicates or name nothing real.
- N1: fewer than 240 instructions after the dedupe, or an adversary's random sample of 30 finds more than 3 that
  are the same operation under a new name.
- N2 and N3: reported as measured. A miss is a finding, not a reason to re-run.

## The team and who does what

The living judge is this session. The imaginary team of humans (the agent roster in `.claude/agents/`, plus plain
workers): prereg-clerk seals this file and later checks the result against it; lean-workers turn the reactor
register's rows into operating instructions and the roles library's 1,181 roles into operational lens questions;
plain workers write candidate batches in isolation; graveyard-keeper checks the new reactors against the graveyard
and `bans.txt`; red-team-pair writes the case for the result and a fresh agent attacks it; numbers-auditor checks
every number in the growth report against its source. None of them judges a candidate.
