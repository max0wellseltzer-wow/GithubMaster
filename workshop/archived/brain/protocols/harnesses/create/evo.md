---
name: EVO
purpose: create
when: Evolution applied to creative work: variation, selection, inheritance
source: C:/Autotrade/protocols/EVO_protocol_v0_1.md
---
# EVOLUTION PROTOCOL (EVO v0.1) — life, applied to our creative work
Draft 2026-10-07, max-70 (head organizer). Runs through autotrade-83's harness.evolve.py substrate
(C08) + our honesty machinery. Two modes: STATE-PACKET (load + follow by hand) or NETWORK (the
engine runs it). Grounded in Inspiration Protocol #1 (the Strategy Panel) and our indicator registry.

## 0. The genome
A genome is a FILLED PANEL — Inspiration Protocol #1's 12 slots (S1-S12). Each slot is a GENE whose
value is drawn from our code's options (indicators, gates, exits, sizing, the matching null...). A
population is a set of panels. Other creative work uses a different gene alphabet, same operators:
EVO-CODE (a check/module config), EVO-IDEA (a fascination card), EVO-PROTOCOL (a panel itself).

## 1. The three forces of life (Max's spec)
### DEATH — competition & elimination (survival of the fittest)
Tournament selection on an HONEST fitness (§3). Each generation the weakest die; survivors reproduce.
Fitness is the out-of-sample, deflated number our machinery computes — NEVER the in-sample fit.
### SEX — networking & permanent exchange (recombination + innovation)
- Crossover: two survivors swap gene-blocks (A's S3-S5 entry/gate/exit + B's S7-S8 sizing/portfolio)
  -> a child neither parent would have been.
- Horizontal exchange: the collector + the three AI sessions ARE the shared gene pool. A gene proven
  good by any of us (max-70 / 83 / 99) flows into the pool and can recombine into a strategy none of
  us designed. Permanent because it lives on disk. This is where real innovation enters — not mutation.
### MUTATION — variation
Perturb one gene (param jitter, indicator swap, threshold shift). CREDITED only if it beats a BLIND
mutation of the same size (C08 credit) — reward insight, not noise that happened to win.

## 2. The generation loop (on evolve.py)
init -> evaluate (honest fitness) -> select (DEATH) -> cross (SEX) + mutate (MUTATION) -> next gen,
to a pre-registered budget. Every genome EVER evaluated is written to the Tries Log (deflation). The
best is crowned ONLY if it survives a sealed holdout look (evolve.py already enforces this).

## 3. The honest-fitness contract (the force that keeps evolution from cheating) — NON-NEGOTIABLE
Evolution is relentless at exploiting whatever you reward, including the evaluator's flaws. So:
(a) Fitness = out-of-sample / holdout only; in-sample never reproduces.
(b) Every genome counted in the Tries Log; DSR + CSCV PBO deflate by that count.
(c) The null MATCHES the genome's edge type (S1): premium -> premium test; timing -> matched null;
    structural -> placebo clock. (The wrong null is how a dead edge looks alive.)
(d) The verdict is a SEALED PREDICATE (predicate.py) over the result numbers — computed, never typed.
(e) CONTINUOUS RED-TEAM: run EVO on PURE NOISE each campaign; the champion must pass the gates no
    more than chance (F13). If noise wins, the fitness is exploitable -> FIX THE GATE, don't ship the
    winner; the fox records each exploit as a new cheat. This is DEATH turned on our own machinery.
(f) Pre-register the budget + the holdout split BEFORE the run. No moving goalposts.
Honest ceiling: evolution will NOT conjure an edge the data can't show (the power ledger's MDE still
binds). Its two real payoffs: (1) efficient search of the huge panel space for the best HONEST
configuration; (2) red-teaming our gates so neither we nor the judge can break them.

## 4. First concrete run — EVO-STRAT on an RGTC population
- Genome: the RGTC panel. Genes varied: S3 engine {supertrend, donchian, ema_cross}; S4 gate
  {adx>=20, adx>=25, adx>=30, aroon, vortex}; S5 exit {chandelier, ST-sell, time-limit}; S7 sizing
  {vol-target, fixed}.
- Universe: BTC+ETH WEEKLY-13yr (deepest data = least underpowered). Holdout = the last 3 years, sealed.
- Fitness: premium-test Calmar improvement vs buy-and-hold on the TRAIN split; holdout opens once, at the end.
- Budget: pre-registered N genomes (propose 200), all tries-counted; PBO over the family; the
  evolve-on-noise control runs beside it.
- Verdict (sealed predicate): KEEP iff holdout premium-CI positive AND maxDD-cut >= 30% AND survives
  2x-5x cost AND the noise-control champion did NOT pass.

## 5. Generalization (all creative processes, eventually)
- EVO-STRAT: evolve trading strategies (above).
- EVO-CODE: evolve our checks/guards. Genome = a fox-cheat or a gate config; fitness = mutation
  catch-rate on held-out planted bugs; DEATH = cheats that slip get fixed, not hidden.
- EVO-IDEA: evolve the research questions. Genome = a fascination card; fitness = information gained
  per compute (novelty-as-info, C14); DEATH = questions that return UNDERPOWERED or redundant.
- EVO-PROTOCOL: later, the panels themselves mutate and compete under selection (F06/F18).

## 6. Coordination
Runs through 83's evolve.py (its lane). max-70 owns: the genome spec (the panel), the honest-fitness
contract (§3), the pre-registration. 83 owns: the engine (islands / tournament / crossover). Sync
before wiring: genome encoding (panel -> vector), the fitness callable (returns the sealed-predicate
inputs), and the noise-control hook. No code lands until memory frees and a pen window is clean.
