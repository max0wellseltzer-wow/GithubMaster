# Prompt 19 - Idea bank triage (every idea from Max's lists, made actionable)

> **Autotrade binding (read first).** Max pasted three idea lists for an "AI Effort-Relief Network": 15
> proof-carrying ideas, about 30 extensions, and a 100-idea list (incl. "52 more"). This prompt turns every one of
> them into a decision. Run it whenever a new idea list arrives or a cycle needs its next build.
>
> **The task.** For each idea below:
> 1. Classify it **RELEVANT**, **LATER**, or **OUT**:
>    - RELEVANT = it maps onto an existing Autotrade primitive (a chain, a certificate, a gate, the Tries Log, the
>      registry, the pen) AND a deterministic stdlib test can show it red on a planted failure and green on the
>      honest twin AND it serves a needed use (results Max can trust, or less repeated work per trusted result);
>    - LATER = valuable, but not mappable yet - say what would make it mappable;
>    - OUT = needs multiple tenants, real-order execution (D22), TradingView automation (D1), paid services, or a
>      federation - name the constraint.
> 2. For RELEVANT ideas, say the state: **BUILT** (name the module/function - verify by reading the code, never
>    from memory), **BUILDING** (in `tv_core/relief.py` or `experiments/effort_relief_trial.py`, written 2026-10-10 -
>    re-check), or **TO BUILD** (the next cycle candidates).
> 3. Every TO BUILD idea goes through lace-cycle + code-cage: card (PLAIN → BURNED → BARS → DOOR → SPARK), a test
>    red on the old code, planted mutants, a receipt, RENT. Readability outranks cleverness.
> 4. Keep the rejected ones with their reason in `../../design_state.md` so nobody regenerates them.
> 5. Name the likely prior-art category for each RELEVANT idea (Make/Bazel, truth-maintenance systems, W3C PROV,
>    CRLs, circuit breakers, CRDTs ...). "Novel" is never claimed from a search that found nothing.
>
> The pre-filled classification below was made 2026-10-10 by reading C:\Autotrade (read-only). Treat it as the
> starting state, not a verdict: re-check any row before you build on it.

## List 1 - the 15 proof-carrying ideas

| # | Idea - mechanism | Class | State / where / why |
|---|---|---|---|
| 1 | "Proof-carrying" work network - every reusable result travels with its evidence, assumptions, method, limitations and conditions of validity | RELEVANT | BUILT: `certificate.issue` (digests, checks, limits, scope, provenance, depends_on). Prior art: proof-carrying code, W3C PROV |
| 2 | A compiler for human intent - request → typed, testable plan (outcome, constraints, unknowns, permissions, acceptance tests, stop conditions) | RELEVANT | BUILT for trading decisions: `tv_core.decision` (pre-registration). General tasks: LATER |
| 3 | A recomputation market - reuse, fresh compute and a human check bid; choose by risk, freshness, cost, evidence | RELEVANT | BUILT as a policy table, not a market: `certificate.POLICY`. A market adds nothing at N=1 |
| 4 | A "forgetting with consequences" engine - delete content, keep dependency tombstones | RELEVANT | BUILT: deleted input → MISSING → RECOMPUTE transitively (digest kept, content not) |
| 5 | A disagreement-preserving memory - disputes as objects with shared/independent evidence and the settling experiment | RELEVANT | BUILT in part: `certificate.conflict` (quarantine). TO BUILD: a "settled by" field naming the experiment |
| 6 | A counterfactual effort ledger - estimate what would have happened without reuse | RELEVANT | BUILT for compute: `savings()["seconds_avoided"]`; human effort unmeasured |
| 7 | An uncertainty compiler - vague doubt → targeted check (freshness check, unit check, lineage check) | RELEVANT | BUILT: `relief.next_step` |
| 8 | A reversible-action envelope - each action declares scope, effects, undo, approval conditions | OUT | the system takes no external actions (D22, D1); git is the undo for code |
| 9 | A knowledge immune system - watch for suspicious changes, quarantine, trace descendants, smallest test | RELEVANT | BUILT: speed quarantine (`_too_fast`), conflict quarantine; BUILDING: `relief.blast_radius` |
| 10 | A "do nothing" planner - stop, wait, ask, or leave low-impact uncertainty unresolved | RELEVANT | BUILT: OPEN provenance ("I don't know yet", reusable) + `certificate.shelf`; `harness.sequential` stop rule |
| 11 | A provenance-preserving social network for work | OUT | no social network; lineage itself is BUILT (`independence`) |
| 12 | A maintenance-aware memory - expected future value vs upkeep before saving | LATER | needs a measured upkeep cost; `relief.retirement` is the after-the-fact half |
| 13 | A "human question compiler" - the smallest question that changes the plan | LATER | today a rule (D69) + YOUR_TASKS "Type: ..." lines |
| 14 | A trust budget spent, not asserted - operating envelope earned by measured performance | RELEVANT | BUILT: HIGH-risk POLICY row uses the producer's measured record (TRUSTED_AFTER, MAX_ERROR) |
| 15 | A network that learns when not to share | LATER | sharing = git push; a pre-push sharing check is the concrete form |

## List 2 - the extensions

| # | Idea - mechanism | Class | State / where / why |
|---|---|---|---|
| 16 | Decision shadow - keep the strongest rejected alternative and why | LATER | needs a decision record with alternatives; design_state.md does it by hand |
| 17 | Blast-radius map - which downstream results depend on this one | RELEVANT | BUILT: `relief.blast_radius` |
| 18 | Decomposition thermostat - split only when it pays, merge back otherwise | OUT | no task planner |
| 19 | Minimum sufficient evidence finder - the smallest check that would change the decision | RELEVANT | BUILT: `relief.next_step` |
| 20 | Context-compression receipt - what a summary kept, dropped, judged irrelevant | LATER | STATE_PACKET is generated from records; omissions are not listed |
| 21 | Knowledge half-life estimator - learn refresh intervals per kind of information | RELEVANT | BUILT: `relief.half_life` |
| 22 | Workflow canary - known tasks run periodically through important workflows | RELEVANT | BUILT: `tv-tests/experiments/validation_campaign.py`; TO BUILD: put it on the cadence |
| 23 | Assumption-change interrupt - notify only those whose decisions depend on a changed assumption | RELEVANT | BUILT as `certificate.stale` (files); assumptions as files is the bridge |
| 24 | Proof debt register - results used with weaker evidence than policy wants | RELEVANT | BUILT: `relief.proof_debt` |
| 25 | Semantic diff for knowledge - corrected fact vs changed assumption vs new source vs wording | RELEVANT | BUILT: `relief.semantic_diff` |
| 26 | Retrieval abstention - "similar material found, none safely applicable" | RELEVANT | BUILT: `relief.why_not` |
| 27 | Reuse receipt - what was reused, why it applies, what was rechecked | RELEVANT | BUILT: `Assessment.line()`; BUILDING: `relief.why_not` |
| 28 | Human attention exchange rate - does automation save more attention than it costs | LATER | human attention is not measured anywhere yet |
| 29 | Personal preference scope fence | LATER | preferences are unscoped memory files |
| 30 | Same-source detector - shared origins across citations, data, model outputs | RELEVANT | BUILT: `certificate.independence`; `harness.sketches` |
| 31 | Reversibility scorecard | OUT | no external actions (D22) |
| 32 | "Stale but useful" label - not safe to rely on, still useful as history | RELEVANT | BUILT in part: RECOMPUTE rows in `shelf()` keep what was tried |
| 33 | Failure rehearsal mode | LATER | the monthly fire drill is a cadence duty, never done |
| 34 | Model capability envelope - tested task types, weaknesses, cost | LATER | `harness.credit` + `producers()` are the measured base |
| 35 | Decision expiration on events | RELEVANT | BUILT: freshness on file change; `use_by` for time |
| 36 | Context firewall - retrieve by purpose and permission | OUT | one user; private folder already excluded by rule |
| 37 | Cheap experiment first planner | RELEVANT | BUILT as discipline: `tv_core.decision`, fascination-forge; BUILDING: the trial |
| 38 | Knowledge fork - adapt a shared workflow, track upstream corrections | LATER | clones + land fork code, not knowledge |
| 39 | Quiet failure detector - outcomes that look fine but need hidden repair | RELEVANT | BUILT in part: `certificate.surprises` (the same correction twice) |
| 40 | Coordination debt map - who is blocked on whom | LATER | YOUR_TASKS + issue #33 are the hand version |
| 41 | Minimum viable memory mode | LATER | |
| 42 | Policy simulator - preview what a policy change would change | RELEVANT | BUILT: `relief.simulate` |
| 43 | Reliability inheritance - derived result no stronger than its weakest critical dependency | RELEVANT | BUILT: worst upstream decision decides (`_assess`, `_SEVERITY`) |
| 44 | Source diversity budget - consequential claims need different origins | RELEVANT | TO BUILD: a POLICY row "HIGH risk needs one INDEPENDENT corroboration" (uses `independence`) |
| 45 | Stop-work signal - any component halts on a broken assumption | LATER | the guard hooks (Max's T8) are the enforcement point |
| 46 | Reconstruction challenge - can another agent reproduce it from stored evidence | RELEVANT | BUILT: `relief.reproduce` |
| 47 | Work provenance timeline - how a conclusion evolved | RELEVANT | BUILT in substance: the chain is the timeline; BUILDING: `semantic_diff` explains each step |
| 48 | Shared uncertainty pool - unresolved questions coordinated once | RELEVANT | BUILT: OPEN certificates + `shelf()` |

## List 3 - the 100-idea list (incl. "52 more")

| # | Idea - mechanism | Class | State / where / why |
|---|---|---|---|
| 49 | Typed intent contract | LATER | general tasks are prose; trading decisions are covered by `tv_core.decision` |
| 50 | Outcome, not task, memory | LATER | |
| 51 | Plan with a proof obligation | RELEVANT | BUILT: `tv_core.decision` (no filing without a falsifier) |
| 52 | Semantic type system for claims (observation / estimate / prediction ...) | RELEVANT | BUILT in part: PROVENANCE vocabulary; TO BUILD only if claims start crossing types |
| 53 | Claim compiler - paragraph → atomic claims with evidence | LATER | |
| 54 | Dependency-aware uncertainty calculus | LATER | decisions propagate; numeric uncertainty does not |
| 55 | Assumption budget | LATER | |
| 56 | Decision margin test | LATER | would sit on top of `harness.gates` |
| 57 | Value-of-information planner | LATER | |
| 58 | Uncertainty stop rule (predeclared) | RELEVANT | BUILT: `harness.sequential`; pre-registration |
| 59 | Negative knowledge index - dead ends and where they failed | RELEVANT | BUILT: RULED_OUT provenance + `shelf()`; the Tries Log |
| 60 | Counterexample generator for rules | RELEVANT | BUILT: `harness.nullmodel`, `tv_core.mutate` |
| 61 | Scope-expansion alarm | RELEVANT | BUILT: OUT_OF_SCOPE (any task key the certificate does not match) |
| 62 | Semantic checksum for summaries | LATER | |
| 63 | Lineage graph with causal labels | RELEVANT | BUILT in part: depends_on vs CONFLICT vs REFUTED; "independently confirmed" is TO BUILD with idea 44 |
| 64 | Source-identity resolver | RELEVANT | BUILT: digest identity of inputs (`independence` SHARED_INPUTS) |
| 65 | Calibration profile by task and context | RELEVANT | BUILT: `producers()`, `harness.credit`; per-context split is LATER |
| 66 | Capability drift monitor | RELEVANT | BUILT: `tv_core.drift` |
| 67 | Model-independent acceptance layer | RELEVANT | BUILT: gates + forward record are defined outside the producing model |
| 68 | "Second method" verifier | RELEVANT | BUILT: D29 second-route compare (tv-screener) |
| 69 | Verifier independence audit | RELEVANT | BUILT: `independence` on producer and verifier certificates |
| 70 | Adversarial evidence test | RELEVANT | BUILT: the trial plants duplicated, stale and tampered evidence |
| 71 | Confidence under distribution shift report | LATER | |
| 72 | Uncertainty-preserving interface | RELEVANT | BUILT: `Assessment.line()` (separate facts, no badge) |
| 73 | "Why now?" explanation | LATER | |
| 74 | Retrieval audit trail | RELEVANT | BUILT: USE records; BUILDING: `why_not` |
| 75 | Retrieval counterfactual | LATER | |
| 76 | Memory collision detector | LATER | |
| 77 | Context provenance label (user / org / inference / agent) | RELEVANT | BUILT: PROVENANCE (USER_ASSUMPTION, LLM_HYPOTHESIS, MEASURED ...) |
| 78 | Memory consent receipt | OUT | one user, no consent flows |
| 79 | Privacy-preserving reuse proof | OUT | research-grade cryptography for a single-user workspace |
| 80 | Minimum disclosure planner | LATER | becomes relevant when paid APIs arrive (T9) |
| 81 | Data-flow budget | LATER | as 80 |
| 82 | Permission lease | OUT | multi-tenant; the pen is the one lease that matters |
| 83 | Capability-limited tool sandbox | RELEVANT | BUILT: `tv_core.capability` cells |
| 84 | Consent-aware memory layer | OUT | one user |
| 85 | Sharing-risk preview | LATER | a pre-push scan |
| 86 | Deletion-propagation proof | OUT | append-only by design |
| 87 | Privacy vs provenance policy switch | OUT | settled by rule: sensitive values are never written to chains |
| 88 | Local-first execution planner | RELEVANT | BUILT by construction (everything local) |
| 89 | "Right not to remember" | LATER | a session can simply not certify; making it explicit is cheap if wanted |
| 90 | Reuse externality ledger | LATER | |
| 91 | Contribution credit for maintenance | LATER | `tv_core.rent` is adjacent |
| 92 | Knowledge commons governance protocol | OUT | no commons; DECISIONS.md governs |
| 93 | Disagreement quorum | OUT | one human |
| 94 | Conflict-of-interest annotation | LATER | |
| 95 | "Consensus is not evidence" guardrail | RELEVANT | BUILT: `independence` |
| 96 | Agent diversity test | LATER | |
| 97 | Coordination protocol for agents (proposer / checker / challenger) | LATER | |
| 98 | Challenge token - reserved compute for disconfirmation | RELEVANT | BUILT as practice: fascination-forge noise worlds, null models |
| 99 | Minority-report mechanism | LATER | |
| 100 | Decision ownership field | RELEVANT | BUILT: DECISIONS.md rows; D22 makes money Max-only |
| 101 | Human review quality monitor | OUT | one reviewer |
| 102 | Reviewer load balancer | OUT | one reviewer |
| 103 | "One question, one decision" clarification rule | RELEVANT | BUILT as rule (D69, no repeat questions) |
| 104 | Preference learning boundary | LATER | |
| 105 | Decision fatigue detector | LATER | |
| 106 | Workflow attention profile | LATER | |
| 107 | Queue-aware planner | LATER | the tick window is the queue |
| 108 | Work batching with freshness limits | RELEVANT | BUILT in part: `append_many` batches the tick; `use_by` bounds staleness |
| 109 | Graceful degradation mode | RELEVANT | BUILT: no-SPOF rule + PARTIAL status |
| 110 | Failure containment cell | RELEVANT | BUILT: capability cells, clones, one writer |
| 111 | Circuit breaker for suspicious automation | RELEVANT | TO BUILD: on the tick (duration / row-count anomaly), same shape as `_too_fast` |
| 112 | Blast-radius rehearsal | RELEVANT | BUILT: `relief.blast_radius` (run it before a change) |
| 113 | Rollback ledger | LATER | |
| 114 | "Safe to retry?" classifier | LATER | |
| 115 | Idempotency contract for tools | LATER | |
| 116 | Partial completion protocol | RELEVANT | BUILT: PARTIAL status, torn-tail set-aside |
| 117 | Repair planner, not a retry loop | LATER | |
| 118 | Failure fingerprint library | RELEVANT | BUILT: errata CLASSES; `surprises()` |
| 119 | Silent labor detector | LATER | |
| 120 | User effort receipt | LATER | |
| 121 | Maintenance cost forecast | LATER | |
| 122 | Retirement by default | RELEVANT | BUILT: `relief.retirement` (lists, never deletes) |
| 123 | Dependency ownership map | LATER | `wiremap` lists edges, not owners |
| 124 | Change impact rehearsal | RELEVANT | BUILT: `relief.simulate` for policy; `stale()` for files |
| 125 | Version migration assistant with evidence | LATER | |
| 126 | Design debt ledger | RELEVANT | BUILT in substance: errata + SEED lines + design_state.md |
| 127 | Complexity budget | RELEVANT | BUILT: `tv_core.rent`, code-cage RENT |
| 128 | "Simple solution challenge" | RELEVANT | BUILT as process: code-cage PLAIN; prompt 17 |
| 129 | "Mechanism, not metaphor" review | RELEVANT | BUILT as process: code-cage BARS need a CHECK; this skill's rule |
| 130 | Novelty provenance trail | LATER | |
| 131 | Contribution-to-learning metric | LATER | |
| 132 | Portfolio of reversible experiments | RELEVANT | BUILT: `experiments/sketches/` + wip branches |
| 133 | Kill criterion before build | RELEVANT | BUILT: pre-registration; every TO BUILD here needs one |
| 134 | Benchmark that includes "no system" | RELEVANT | BUILT: the trial's always-recompute arm |
| 135 | Randomized reuse trial | RELEVANT | BUILT: `experiments/effort_relief_trial.py` |
| 136 | Trust calibration experiment | LATER | needs a human in the loop |
| 137 | Evaluation set that evolves carefully | RELEVANT | BUILT: tests.json only grows; registered tests are never weakened |
| 138 | Outcome audit independent of the system | RELEVANT | BUILT: forward record; D30 external review |
| 139 | Metric gaming review | RELEVANT | BUILT as rule ("metrics are diagnostics, never targets") |
| 140 | Benefit distribution report | OUT | one beneficiary |
| 141 | Refusal quality metric | LATER | |
| 142 | "Safe uncertainty" mode - useful partial answer, unknowns marked | RELEVANT | BUILT: OPEN certificates; UNCALIBRATED marker in gate reports (errata E20) |
| 143 | Decision reversibility gradient | OUT | no external actions |
| 144 | Future-self handoff | RELEVANT | BUILT: `tv_core.state_packet`; SEED lines |
| 145 | Work expiration event | RELEVANT | BUILT: `use_by`, freshness |
| 146 | Known-change detector | RELEVANT | BUILT: per-file digests in `assess` ("changed" names the files) |
| 147 | "Why not me?" routing explanation | OUT | no routing |
| 148 | Portable work passport | RELEVANT | BUILT: `relief.passport` / `check_passport` |
| 149 | Trust boundary visualizer | LATER | `wiremap` is the data |
| 150 | A system that earns the right to disappear | RELEVANT | the honest test: the trial's always-recompute arm may win at Autotrade's scale - if it does, say so |

## The deeper pattern (kept from the paste, as the question to keep asking)

"Can the network reliably tell when it is saving effort, when it is merely hiding effort, and when the safest
optimization is to do less?" In Autotrade the answer is measured, not argued: `savings()` for compute, the trial
for reuse vs recompute, and nothing yet for human effort - which is the largest unmeasured term.

## Tally (2026-10-10, counted from the tables)

150 ideas: RELEVANT 79 (BUILT or BUILT-in-part 55, BUILDING 21, TO BUILD 2 - #44 source-diversity row and
#111 tick circuit breaker - and 1 that is a test rather than a feature, #150), LATER 53, OUT 18.
Four BUILT rows also carry a TO BUILD extension (#5 settled-by field, #22 canary on the cadence, #52, #63).
Recount after every landing.
