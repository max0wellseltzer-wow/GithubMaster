# Running the primordial soup again

Three ways, cheapest first. Each is saved; none needs this session.

## 1. By hand (0 agents, ~2 minutes)

```
git fetch --unshallow origin                                   # once, if the clone is shallow
cd workshop/research/2026-12-14_primordial-soup
python -B primordial.py run --seed <N> [--feed w1,w2] --quiet  # history soup -> soup-<N>.json, bestiary
python -B primordial.py probe <name>                           # where it fired, ! = a fix followed
python -B primordial.py hatch <name>                           # births/<name>.py, a draft hook
python -B matter.py boil --seed <N> [--ideas DIR] [--ops a,b] [--matches 6]   # matter soup -> nursery/
```
Then read `nursery/` yourself with the five fascinations (FASCINATIONS.md) and kill what GHM already has
(`graphify def`, `graphify query`).

## 2. The saved workflow (many agents, a plan gate)

`.claude/workflows/primordial-soup.js` (spec: `workshop/build/templates/ops-spec.primordial-soup.json`):
ledger rules -> Boil (scout runs both engines) -> canary -> Fascinate (one agent per child) -> Kill (2 skeptics) ->
dedup -> Arena (blind pairwise, top 3) -> critic -> report -> GATE -> Prove (red first) -> Build -> Sweep.
`python -B workshop/build/flowGHM.py check primordial-soup` dry-runs it for 0 tokens (FLOW OK, 8 phases, chaos clean).
The Workflow tool is denied in this repo's sessions (README, `.claude/workflows/`); turn it on first with
`python loadout/kits/limit/tools/tools.lean/install.py . --keep Workflow` and a new session. Rough cost: 7 agents
for the canary (~0.5-0.8M tokens), 15-25 for a full run.
To change it: edit the spec, `python -B workshop/build/opsGHM.py search <spec>`, then `compile` (the old .js is
never overwritten: give the new one a new name).

## 3. The expansion (scheduled within 4 days of 2026-12-14, Max's ask)

The three inspirations in PROMPT.md, as jobs:
1. Point the history soup at itself: `--feed primordial,matter,claims` and see whether it predicts its own repairs.
2. New operators from Max's idea files: OSCILLATOR (the mutation rate swings by generation) and CUT-OFF (a child cut
   mid-line and fed back as its own parent); a 24-operator selftest.
3. A predator population (red-queen, evolution-arena): skeptics as code (graph lookups) co-evolving with the
   children, so fitness includes "the graph cannot find it".
4. prophet x claims.ahead: replay transcripts the way deck's `lace/prophet.py` does, to put the number claims.ahead
   says it lacks ("Measured: not measured") on it: how often it fires, how often the next person turn corrects.
5. Bench `births/mizueth.py` (one warning a turn at most) against bare on a task that re-edits files.
