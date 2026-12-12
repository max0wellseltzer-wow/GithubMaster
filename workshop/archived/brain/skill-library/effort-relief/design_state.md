# Effort-relief layer - ITERATIVE DESIGN STATE

The one living record for every run of this skill's prompts. Read it first; update it last. Never rewrite an
older section: append a dated one, update the STATE block, add a change-log line. Rejected ideas keep their reason.
Epistemic labels: Established / Observed (read from a file or tool output that session, named) / Assumed /
Inferred / Speculative / Unknown.

## STATE (as of 2026-10-10)

**Current best hypothesis.** *(Inferred)* The certificate chain IS the reusable-work model Max's prompts describe:
`tv_core.certificate` already keeps integrity, freshness (files + use_by), verification, applicability, provenance
(incl. OPEN / RULED_OUT), upstream, conflict and speed as separate facts, and a POLICY table turns them into
REUSE / VERIFY / RECOMPUTE / REJECT with a reason. What the prompts add that is worth building are LENSES over that
chain (`tv_core/relief.py`: next_step, why_not, blast_radius, proof_debt, semantic_diff, half_life, simulate,
passport/check_passport, reproduce, retirement) - not a network, not a new store.

**Smallest decisive experiment.** *(Assumed design, not yet run)* A seeded randomized trial
(`experiments/effort_relief_trial.py`): the same synthetic task stream with planted staleness, scope drift,
correlated (copied) evidence and tampering, served three ways - (a) always recompute, (b) naive cache keyed on the
task, (c) certificate-guided reuse. Outcomes: compute cost per accepted outcome, inappropriate reuse (served a
wrong/stale value), unnecessary recomputation. **Kill criterion, declared before the run:** if (c) does not cut
cost per accepted outcome against (a) while keeping inappropriate reuse at or below (a)'s - or if (b) matches (c)
on both - the certificate layer is not earning its rent at this scale, and that is reported as the result.

**Strongest competing architecture.** *(Inferred)* No system: recompute everything and keep git history. At
Autotrade's scale (one PC, results that take seconds to minutes) recomputation may be cheaper than any reuse
machinery; what the chain buys is then not effort relief but TRUST (tamper evidence, provenance, refutation that
flows downstream). If the trial kills reuse, the honest framing becomes "certificates for trust, recompute for
values".

**Assumptions most likely to be wrong.**
1. *(Assumed)* That compute seconds are the effort worth saving. The largest unmeasured cost is Max's attention
   (reading reports, answering task-file questions) and session time; nothing measures either today.
2. *(Assumed)* That results are expensive enough to reuse. Unknown until the trial and real `savings()` numbers
   accumulate. *(Observed 2026-10-10)* `C:\Autotrade\shared\certificates.chain.jsonl` does not exist yet: no real
   producer issues certificates, so every claim about live reuse is untested.
3. *(Assumed)* That file digests capture "what a result rests on". Results that depend on live data fetched over
   the network, or on wall-clock time, are only covered by `use_by`.
4. *(Assumed)* That one producer's refutation record is a fair reliability measure with so few certificates;
   TRUSTED_AFTER = 20 means HIGH-risk results are VERIFY for a long time - by design, possibly too long.

**Unresolved questions.**
- What does Max want measured as "effort" - his minutes, session minutes, compute, or tries spent?
- Should real gate / backtest outputs start issuing certificates now (wiring), or only after the trial?
- How should a certificate represent "independently confirmed" (a CORROBORATES record?) so a source-diversity rule
  (idea #44) can require it for HIGH risk?

**Highest-value experiments.**
1. The randomized reuse trial above (decides whether reuse is worth anything here).
2. Wire ONE real producer (e.g. the gate report) through `reuse_or_compute` for two weeks and read `savings()`,
   `surprises()`, `proof_debt()` from the live chain - measured, not simulated.
3. A blast-radius rehearsal: refute one real upstream certificate on a copy of the chain and check that every
   descendant flips to REJECT and nothing else does.
4. *(added 2026-10-10 08:25Z, Max's direction)* The apprentice network (experiments/apprentice.py): find the first
   chore on which its exam ADMITS and its audits hold; measure teacher tokens saved. First chore (errata classes,
   79 examples / 12 classes) was NOT_ADMITTED; it waits on Max approving the 26 proposed classes (more examples).

**Ideas rejected (here and now) and why** - do not regenerate without new justification:
- Federation / peer-to-peer / multi-node topology: one PC, one writer (D44); git already merges the cloud branch.
- Reputation markets, contribution credit economies, compensation models: no community; measured records
  (`producers()`, `tv_core.rent`) replace reputation by design.
- Multi-tenant permission leases, consent receipts, tenant isolation: one user; the pen is the one lease that matters.
- Agent swarms and multi-agent voting: agreement between dependent agents is one result twice
  (`certificate.independence`); a 4 GB machine pays for every extra agent.
- Real-order action envelopes, reversibility scorecards for actions, approval gates for trades: forbidden by D22
  (no real orders) and D1 (no TradingView automation) - the system takes no external actions.
- Semantic (embedding) retrieval: a new dependency is Max's decision, and exact keys (claim, producer, scope) are
  enough at this scale.
- Physical deletion and deletion-propagation proofs: chains are append-only by invariant; the answer is "never
  write sensitive values" plus dependency tombstones (missing input → MISSING → RECOMPUTE).

**Risks not yet addressed.**
- Human effort is invisible to every metric here; "saved" may mean "moved to Max".
- A lens nobody runs is dead weight: each relief lens needs a caller (health page, state packet, or a cadence duty)
  or a RENT verdict that removes it.
- The backup target (E: drive) fails writes *(Observed 2026-10-10)*; append-only history with no working backup
  is a single point of failure.

**Areas not yet explored.** Prompts 08 (protocol), 10 (incentives), 12 (privacy), 14 (interface), 16
(governance), 21 (beyond the system) have not been run as design exercises; 18/19 have been triaged only.

## 2026-10-10 05:30Z - the trial ran; the lenses landed

*(Observed: `experiments/effort_relief_trial.py`, seed 20261010, 400 tasks per arm, 12 series x 2 windows, run on
the live tv-core 223cd16; output in `experiments/EFFORT_RELIEF_TRIAL_2026-10-10.txt`.)* Pre-registered K1
(any wrong CERT value) and K2 (CERT > 50% of ALWAYS's computes at p=0.05) both SURVIVED:

| p (a series rewritten per task) | ALWAYS computes | NAIVE wrong | CERT computes | CERT wrong | CERT ms/task first -> last 10% | break-even compute |
|---|---|---|---|---|---|---|
| 0.0  | 400 | 0   | 24 (6%)   | 0 | 28.0 -> 41.3  | 36 ms |
| 0.05 | 400 | 174 | 52 (13%)  | 0 | 26.0 -> 48.1  | 41 ms |
| 0.3  | 400 | 339 | 154 (38%) | 0 | 29.1 -> 74.2  | 83 ms |
| 1.0  | 400 | 365 | 285 (71%) | 0 | 33.4 -> 113.5 | 265 ms |

What it settles and what it does not:
- *(Observed)* A plain cache is dangerous: 174 of 400 answers wrong at the lowest change rate tried.
- *(Observed)* Certificate reuse is safe on this workload and saves most computes when data changes slowly.
- *(Observed)* The bookkeeping is NOT free and grows with the chain: every call re-verifies every entry's hash
  (profile: 175k entry_hash calls in 300 tasks; Chain.append and read_verified dominate). Below the break-even
  compute cost, recomputing beats reusing - the counterintuitive case is real and measured, not hypothetical.
- *(Inferred)* At Autotrade's scale (screener runs and backtests take seconds to minutes; one certificate per real
  compute) the break-even is far below the compute cost, so reuse pays. A per-tick or per-bar certificate would not.
- *(Unknown)* The trial did not plant copied evidence or tampering (the plan above named them); those are covered
  by unit tests (`independence`, `check_passport`), not by the trial. Still open.
- The cost fix is NOT a verification cache (that weakens tamper evidence: a design decision, not a tweak). The
  existing bound is sealing: a sealed segment is checked by one file hash. Seal the certificate chain the way the
  forward chain is sealed if it ever grows large.

**State changes.** Best hypothesis now Observed-supported on synthetic data; the strongest competitor ("just
recompute") wins only for computes under ~36-265 ms. Next highest-value experiment is unchanged: wire ONE real
producer and read live `savings()` / `proof_debt()` - a lens nobody runs is still dead weight.

## 2026-10-10 08:25Z - Max's direction change: a network that LEARNS the chores (the apprentice), first run

Max (verbatim): "program an AI network that does the tasks AI is convenient for but for the AIs offloading token
intensive effort on relatively simple and doable tasks ... a network that can be taught how to do the things more
efficiently then the AI do them." This is a different mechanism from the certificate chain (which REUSES a stored
result); here a cheap learner is TAUGHT the chore and does new instances itself. Following the protocol rule "if Max
changes direction, follow it", the "network" rejection above stays true for federation / multi-node topology, not for
a learned apprentice. Prior-art category: model distillation / active learning with abstention (selective
classification) and audited fallback.
- *(Observed: experiments/apprentice.py, commit 75cfe46)* one apprentice per chore = a one-layer neural network
  (softmax regression, hashed words + pairs, stdlib); an exam (5-fold out-of-fold answers choose an abstention bar at
  precision 0.85 on >= 25% coverage; the shuffled-label twin must fail it); routing (above the bar the network
  answers, else the teacher or TEACHER_NEEDED); audits every 5th answer against the teacher, demotion on drift.
- *(Observed: experiments/APPRENTICE_ERRATA_2026-10-10.txt)* first real chore, pre-registered: classifying the 27
  unclassified errata from 79 classified ones. Result NOT_ADMITTED - it answered nothing, 0 tokens saved. Post-hoc:
  out-of-fold accuracy 0.42 (floor 0.30), and forced answers would have matched the blind key on 5 of 26 - the exam's
  refusal prevented about 21 wrong labels.
- *(Inferred)* The binding constraint is teaching examples per class (79 over 12 classes), not the learner. The
  errata store grows only by Max's approvals (append-only records), so the next decisive run waits on him.

State changes: the strongest competing architecture is still "the AI does it"; the apprentice beats it only on chores
with enough examples per label - Unknown which chores in Autotrade have them. Highest-value next experiment: the
first chore on which the exam ADMITS and the audits hold, measured in teacher tokens saved.

## CHANGE LOG

- 2026-10-10 - skill created from Max's pastes: 23 prompts (01-22 his pastes, bound to Autotrade; 23 his own
  directive). Initial state written from the code as read that day (`tv_core/certificate.py` incl. lace-cycles 5-6:
  depends_on, stale, independence, conflict, savings, use_by, surprises, OPEN/shelf, speed quarantine). The relief
  lenses and the trial are BUILDING in the same session - re-check their status before relying on them.
- 2026-10-10 05:30Z - relief lenses landed (tv-core 223cd16, 15 tests, 20/20 mutants); the trial ran: K1, K2
  survived; bookkeeping cost measured and growing with the chain (break-even 36-265 ms per compute).
- 2026-10-10 08:25Z - the apprentice network (experiments/apprentice.py, 75cfe46): Max's "network that can be
  taught"; first pre-registered chore (errata classes) NOT_ADMITTED, refusal prevented ~21 wrong labels.
