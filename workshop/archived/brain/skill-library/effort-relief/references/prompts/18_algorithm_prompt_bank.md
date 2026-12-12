# Prompt 18 - The algorithm prompt bank (200 prompts, with Autotrade status)

> **Autotrade binding (read first).** Each line below is a copy-ready code prompt. To RUN one: replace bracketed
> text with Autotrade specifics, state assumptions first, then build it through lace-cycle + code-cage (PLAIN →
> BURNED → BARS → DOOR → SPARK; red on a planted bug, green on the honest twin; tests registered in `tests.json`;
> checks outside :00-:20). Language: Python, stdlib plus each project's pinned dependencies (a new dependency is
> Max's decision). Every number from a file or tool result this session. Before choosing one, read
> `../../design_state.md`.
>
> **Status** (verified by reading C:\Autotrade on 2026-10-10, read-only):
> - **BUILT** - a named module/function already does it (scope notes say where it stops short);
> - **BUILDING** - the session of 2026-10-10 is writing it now in `tv_core/relief.py` (next_step, why_not,
>   blast_radius, proof_debt, semantic_diff, half_life, simulate, passport/check_passport, reproduce, retirement)
>   or `experiments/effort_relief_trial.py` (randomized fresh-vs-reuse trial with a predeclared kill criterion);
>   re-check before relying on it;
> - **CANDIDATE** - fits Autotrade, not built: a valid next cycle;
> - **OUT** - does not fit a single-PC, single-human, falsification-first research workspace (reason given).
>   OUT is a statement about here and now, not about the idea: if Autotrade grows a second user or real
>   execution, re-triage.
>
> Pick the next one by: CANDIDATE with the highest "results Max can trust per hour of build" - and say why.

## A. Network foundations

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 1 | Network topology — "Design and implement a configurable [centralized/federated/peer-to-peer/hybrid] task network in [language]. Define node roles, links, failure boundaries, and a minimal working example." | OUT | one PC + git; no multi-node topology to configure |
| 2 | Node registry — "Implement a registry for people, agents, tools, and services. Support registration, capability updates, expiry, discovery, and removal. Include tests for stale entries." | BUILT | `tv_core.capability` grant/revoke/cell per actor (no discovery or expiry) |
| 3 | Capability matching — "Write an algorithm that matches tasks to nodes based on capability, permissions, cost, latency, and availability. Explain tie-breaking and return an auditable match rationale." | OUT | a handful of actors; matching is a human choice |
| 4 | Network membership — "Implement invitation-based membership with roles, revocation, expiry, and audit logs. Include tests for revoked and expired credentials." | OUT | one human, no members |
| 5 | Federation adapter — "Create an adapter interface that lets independent network instances exchange approved task metadata without sharing private payloads." | OUT | no second instance (the cloud branch converges through git) |
| 6 | Peer discovery — "Implement privacy-conscious peer discovery for [environment]. Avoid exposing unnecessary user or organization information." | OUT | no peers to discover |
| 7 | Topology health — "Write a health-scoring algorithm for network links using latency, error rate, and availability. Keep component health separate from trustworthiness." | OUT | no links; component health is `tv_core.health` |
| 8 | Node heartbeat — "Implement heartbeat tracking with timeout, recovery, and flapping detection. Include deterministic tests using a mock clock." | BUILT | `tv-forward/forward/audit.py` (tick gaps vs the registry); pen liveness in `tv_core.writer` (no flapping detection) |
| 9 | Network partition handling — "Design and code a partition-tolerant task queue. Specify consistency guarantees and how conflicting updates are resolved." | OUT | single machine; git merges are the partition story (`tv_core.land`) |
| 10 | Protocol negotiation — "Implement protocol-version negotiation between nodes, including compatibility checks, graceful rejection, and migration tests." | BUILT | `tv_core.contracts` + CONTRACT_VERSION (all producers/consumers change together; no negotiation needed) |
| 11 | Network simulator — "Build a small simulator for [N] nodes, variable latency, failures, and task traffic. Make scenarios reproducible from a random seed." | OUT | nothing to simulate at N=1 |
| 12 | Routing table — "Implement a routing table that chooses a permitted route to a target node while considering cost, reliability, and data sensitivity." | OUT | no routes |
| 13 | Trust-boundary map — "Create a data structure and renderer for trust boundaries between users, agents, tools, and organizations." | CANDIDATE | `tv_core.wiremap` has edges incl. FORBIDDEN; boundaries are not yet first-class |
| 14 | Network observability — "Implement structured tracing for task hops across nodes, with correlation IDs and sensitive-field redaction." | CANDIDATE | `tv_core.registry` records runs, not hops; no redaction layer |
| 15 | Node quarantine — "Write logic to isolate a node when specified security or reliability signals trigger. Include safe reintegration criteria." | CANDIDATE | result-level quarantine exists (certificate conflict + speed); actor-level would build on `capability.revoke` |
| 16 | Network rate limiter — "Implement per-user, per-node, and per-organization rate limits with fair sharing and tests for burst traffic." | OUT | no multi-user traffic |
| 17 | Load shedding — "Design an algorithm that drops or defers low-priority work during overload without starving critical tasks." | CANDIDATE | real need: the 4 GB PC kills background jobs while the tick runs |
| 18 | Network configuration — "Implement validated configuration for topology, privacy, routing, and limits. Reject unsafe combinations with clear errors." | CANDIDATE | configs are per project (`forward/config.py`); no workspace validator |
| 19 | Network policy propagation — "Write code to propagate policy updates across nodes while detecting version mismatch and failed acknowledgments." | BUILT | `tv_core.promptkit` sync (shared rules generated into every CLAUDE.md) + lint (mismatch = finding) |
| 20 | Topology comparison — "Create a benchmark harness comparing centralized, federated, and peer-to-peer routing under the same simulated workload." | OUT | no topology choice to make |

## B. Task representation and planning

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 21 | Typed task model — "Design typed task, constraint, permission, acceptance-test, and stop-condition structures in [language]. Include serialization and validation." | CANDIDATE | tasks live in prose (progress.txt, task file); no typed task |
| 22 | Intent compiler — "Implement a parser that turns a structured user request into an intent contract. Flag ambiguity rather than silently guessing." | BUILT | for trading decisions only: `tv_core.decision` (pre-registered decision gate, no filing without a falsifier) |
| 23 | Clarification selector — "Write an algorithm that chooses the single user question most likely to change the plan. Include examples where it should ask nothing." | CANDIDATE | today a rule (D69: ask Max only his facts, money, rules), not code |
| 24 | Task decomposition — "Implement task decomposition that splits work only when parallelism, verification, or control benefits exceed coordination cost." | OUT | no planner; decomposition is the session's judgement |
| 25 | Decomposition merger — "Write logic that recombines subtasks when their coordination overhead exceeds expected benefit." | OUT | as 24 |
| 26 | Dependency graph — "Implement a directed task dependency graph with cycle detection, readiness calculation, and incremental updates." | BUILT | `certificate.depends_on` (acyclic by construction: only earlier seqs); `tv_core.wire` loops (Tarjan oracle in tv-shapes) |
| 27 | Critical path planner — "Calculate a task graph's critical path while including tool latency, human review queues, and retries." | OUT | no task graph with durations |
| 28 | Task prioritizer — "Rank tasks using urgency, consequence, reversibility, waiting time, and resource use. Keep policy constraints separate from ranking." | BUILT | `tv_core.improve` (measure weaknesses, rank, propose) |
| 29 | Task scheduler — "Implement a scheduler for human, agent, and tool tasks with deadlines, capacity limits, and starvation prevention." | CANDIDATE | only the hourly tick is scheduled (`forward.schedule`); checks are hand-timed around it |
| 30 | Task cancellation — "Add cancellation propagation to a task graph. Ensure completed side effects are recorded and not falsely reported as undone." | OUT | no task graph runtime |
| 31 | Task state machine — "Implement a typed state machine covering queued, running, blocked, partially complete, verified, accepted, failed, cancelled, and refused." | CANDIDATE | run statuses exist (`tv_core.status`), task states do not |
| 32 | Partial-completion model — "Represent which task components succeeded, failed, or remain uncertain. Provide API examples and tests." | BUILT | RUN_STATUSES incl. PARTIAL (`tv_core.status`); registry records per run |
| 33 | Stop-rule engine — "Implement configurable stop rules based on evidence sufficiency, budget, risk, and expected value of further work." | BUILT | `harness.sequential` (Besag-Clifford: stop as soon as the answer is known) |
| 34 | Task deduplication — "Detect equivalent concurrent tasks without merging tasks that only look similar. Explain matching features and false-merge safeguards." | CANDIDATE | duplicated work across sessions is real (cloud branch, issue #33) |
| 35 | Task fingerprint — "Create a stable, privacy-conscious task fingerprint for comparing task structure without hashing sensitive raw content." | CANDIDATE | certificates key on (claim, producer, scope); no task fingerprint |
| 36 | Acceptance-test generator — "Generate candidate acceptance tests from a task contract, then label which tests require human confirmation." | CANDIDATE | |
| 37 | Outcome model — "Define a machine-readable accepted-outcome model that distinguishes completion, quality, user approval, and policy compliance." | CANDIDATE | "accepted" today = checks passed (`certificate.savings`); gate + forward acceptance not joined |
| 38 | Plan validator — "Implement a validator that checks a proposed plan for missing permissions, unsupported assumptions, cycles, and irreversible actions." | CANDIDATE | |
| 39 | Plan comparison — "Compare candidate plans by total expected effort, risk, latency, reversibility, and uncertainty. Return a Pareto frontier, not one opaque score." | CANDIDATE | |
| 40 | Plan explanation — "Generate a concise, structured explanation of why a plan was selected and what alternatives were rejected." | CANDIDATE | design_state.md keeps rejected ideas by hand |

## C. Reuse, retrieval, and memory

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 41 | Reusable-result schema — "Design a schema for reusable results containing provenance, assumptions, evidence, scope, version, expiry, permissions, and invalidation triggers." | BUILT | `certificate.issue` (inputs+code digests, scope, checks, limits, provenance, risk, depends_on, use_by) |
| 42 | Applicability matcher — "Implement a matcher that decides whether a stored result applies to a new task. Penalize missing context and scope mismatch explicitly." | BUILT | `certificate.assess` applicability (APPLIES / OUT_OF_SCOPE, mismatched keys named) |
| 43 | Reuse decision policy — "Write a policy engine choosing reuse, targeted check, adaptation, recomputation, human review, or refusal." | BUILT | `certificate.POLICY` (REUSE / VERIFY / RECOMPUTE / REJECT, reason per row); no "adapt" |
| 44 | Semantic retrieval — "Implement retrieval combining semantic similarity with hard filters for scope, time, permissions, and version." | OUT | needs an embedding model (new dependency = Max's call); exact keys suffice at this scale |
| 45 | Retrieval abstention — "Add a safe abstention rule when retrieved items are merely similar but not sufficiently applicable." | BUILT | `relief.why_not` (every candidate considered, why each was not reused) |
| 46 | Minimum-context retrieval — "Retrieve the smallest set of memory items needed for a task, expanding only when evidence shows more context matters." | CANDIDATE | session boot reads STATE_PACKET.md; no incremental expansion |
| 47 | Memory deduplication — "Detect duplicate or near-duplicate memories while preserving distinct versions, scopes, and provenance." | CANDIDATE | |
| 48 | Memory conflict detection — "Find conflicting memory entries and represent the conflict without automatically selecting one." | BUILT | `certificate.conflict` (both quarantined to VERIFY until one is refuted) |
| 49 | Memory expiration — "Implement event-based and time-based expiry policies for different information types." | BUILT | event: `certificate.stale` / freshness STALE; time: `use_by` → EXPIRED |
| 50 | Knowledge half-life estimator — "Estimate refresh intervals from observed changes in a source or result. Include safeguards against overfitting sparse history." | BUILT | `relief.half_life` |
| 51 | Memory deletion — "Implement deletion across primary storage, indexes, caches, and derived artifacts. Return an auditable deletion report." | OUT | chains are append-only by design (THE_INVARIANTS); the answer here is "never write it" plus tombstones (52) |
| 52 | Deletion tombstones — "Represent that deleted information once supported a result without retaining the deleted content itself." | BUILT | a deleted input makes freshness MISSING → RECOMPUTE, transitively via depends_on (digest kept, content not) |
| 53 | Memory permission filter — "Filter retrieval by user, purpose, organization, sensitivity, and current authorization." | OUT | one user |
| 54 | Personal preference scope — "Store preferences with task and risk boundaries. Prevent routine preferences from silently affecting high-stakes workflows." | CANDIDATE | preferences live in memory files and CLAUDE.md, unscoped |
| 55 | Memory utility estimator — "Estimate expected future usefulness minus upkeep, privacy, and staleness costs before saving a memory." | CANDIDATE | |
| 56 | Memory retirement — "Identify unused or costly memories for review, archival, or deletion. Do not delete automatically without policy authorization." | BUILT | `relief.retirement` (lens only: lists, never deletes) |
| 57 | Context summary receipt — "Generate a receipt listing information retained, omitted, and uncertain in a task summary." | CANDIDATE | `tv_core.state_packet` regenerates from records, but lists no omissions |
| 58 | Summary fidelity checker — "Compare a summary with its source for preserved claims, caveats, scope, and uncertainty." | CANDIDATE | |
| 59 | Knowledge fork — "Implement forked workflows with upstream version tracking and alerts when upstream changes may matter." | CANDIDATE | clones + `tv_core.land` + wip branches fork code, not knowledge |
| 60 | Memory retrieval audit — "Record why an item was retrieved, which alternatives were considered, and whether it affected the result." | BUILT | USE records from `certificate.reuse_or_compute` (which cert, outcome, seconds); alternatives → `relief.why_not` |

## D. Evidence, provenance, and trust

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 61 | Evidence graph — "Implement a graph linking claims to sources, methods, checks, and derived results. Distinguish support, contradiction, and dependency." | BUILT | certificates: depends_on (dependency), CONFLICT (contradiction), REFUTED; inputs/code digests (sources, methods) |
| 62 | Claim decomposition — "Extract atomic claims from text and represent each with type, scope, evidence links, and uncertainty." | CANDIDATE | claims are one string per certificate |
| 63 | Source lineage — "Detect when sources share an underlying origin, so copied evidence is not counted as independent corroboration." | BUILT | `certificate.independence` (SHARED_UPSTREAM / SHARED_INPUTS / SHARED_CODE / SAME_PRODUCER) |
| 64 | Corroboration analysis — "Calculate evidence diversity using source and method lineage, not citation count alone." | BUILT | `harness.sketches` / `harness.breadth` (N_eff = N²/Σρ²) |
| 65 | Provenance receipt — "Generate a compact machine-readable receipt for a result, including origin, transformations, versions, and checks." | BUILT | `relief.passport` |
| 66 | Evidence freshness — "Implement freshness rules that depend on evidence type and change events rather than one universal TTL." | BUILT | per-file digests (event) + per-certificate `use_by` (time) |
| 67 | Evidence applicability — "Check whether evidence supports the exact claim, population, time period, and decision context." | BUILT | scope keys in `certificate.assess` |
| 68 | Conflicting evidence resolver — "Group conflicting evidence, identify likely causes, and preserve unresolved disagreement for review." | BUILT | `certificate.conflict` quarantine (no cause analysis) |
| 69 | Trust dimensions — "Implement separate fields for provenance, reliability, applicability, freshness, independence, and authorization. Do not collapse them into one score." | BUILT | `certificate.Assessment` (separate facts, no score) |
| 70 | Reproducibility checker — "Re-run a stored method in a controlled environment and report reproducibility separately from correctness." | BUILT | `relief.reproduce` |
| 71 | Independent verifier — "Route a result to a verifier using a different method or evidence source where possible. Detect shared dependencies." | BUILT | D29 second-route compare (`tv-screener/tests/test_second_route_compare.py`); shared deps via `independence` |
| 72 | Proof obligation engine — "Require specified evidence before high-impact actions. Support configurable obligations by action type." | BUILT | `tv_core.decision` (pre-registration; no filing without a falsifier); POLICY HIGH-risk row |
| 73 | Assumption registry — "Track assumptions, owners, evidence, and downstream dependencies. Trigger review when an assumption changes." | CANDIDATE | USER_ASSUMPTION provenance exists; no registry of assumptions |
| 74 | Assumption budget — "Count critical assumptions in a plan and trigger clarification or review when weak assumptions accumulate." | CANDIDATE | |
| 75 | Decision margin — "Estimate whether plausible uncertainty could change the selected action. Skip further research when it cannot." | CANDIDATE | |
| 76 | Value of information — "Estimate whether a proposed search, test, or human question is worth its cost because it may change the decision." | CANDIDATE | `harness.power` answers "how much data", not "is it worth it" |
| 77 | Evidence sufficiency — "Implement task-specific evidence sufficiency rules without treating a model's confidence as proof." | BUILT | `harness.gates` + `harness.power` (decision-time counts) |
| 78 | Uncertainty propagation — "Propagate uncertainty through a dependency graph while accounting for correlated inputs." | CANDIDATE | decisions propagate (worst upstream); quantitative uncertainty does not |
| 79 | Calibration tracker — "Track observed reliability by task type, context, model version, and consequence level." | BUILT | `certificate.producers` (issued vs refuted); `harness.credit` (per exact model id) |
| 80 | Evidence challenge generator — "Generate counterexamples or targeted tests that could disconfirm a proposed conclusion." | BUILT | `harness.nullmodel`; fascination-forge noise red team (`forge_kit.noise_crowning`) |

## E. Verification, evaluation, and learning

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 81 | Risk-based verification — "Select verification effort using consequence, uncertainty, reversibility, and evidence quality." | BUILT | POLICY HIGH-risk row (TRUSTED_AFTER / MAX_ERROR from the producer's measured record) |
| 82 | Targeted-check selector — "Choose the smallest verification check that resolves the most decision-relevant uncertainty." | BUILT | `relief.next_step` (uncertainty compiler: one targeted action per non-REUSE reason) |
| 83 | Fresh-vs-reuse experiment — "Build a randomized evaluation comparing reuse with recomputation on quality, cost, latency, and correction burden." | BUILT | `experiments/effort_relief_trial.py` |
| 84 | Canary task suite — "Create recurring representative tasks that detect workflow, model, and dependency drift." | BUILT | `tv-tests/experiments/validation_campaign.py` (300 seeded replays of the gate) - not yet on a schedule |
| 85 | Distribution-shift detector — "Compare incoming tasks to the validated operating envelope and flag out-of-domain cases." | CANDIDATE | |
| 86 | Regression harness — "Build a test harness for workflow changes with fixed cases, adversarial cases, and expected invariants." | BUILT | per-project `tests.json` + `tv_core.checklog` (check runs record themselves) |
| 87 | Metric gaming audit — "For each evaluation metric, generate ways the system could improve the score while worsening real user outcomes." | CANDIDATE | rule exists ("metrics are diagnostics, never targets"), no audit |
| 88 | Cost-per-accepted-outcome calculator — "Measure compute, tools, latency, human review, correction, maintenance, and recovery per accepted outcome." | BUILT | compute only: `certificate.savings`; human/maintenance effort unmeasured |
| 89 | Counterfactual effort estimator — "Estimate the likely baseline effort without the system, clearly separating measured data from assumptions." | BUILT | compute only: `savings()["seconds_avoided"]` (each reuse credited with its certificate's measured compute) |
| 90 | Silent-labor detector — "Identify repeated user actions that compensate for system weaknesses, such as manual copying or side spreadsheets." | CANDIDATE | |
| 91 | Human correction analysis — "Classify user corrections by cause and identify recurring failures that should become tests or product changes." | BUILT | `certificate.surprises` (same route refuted twice); errata failure classes (`tv_core.errata`) |
| 92 | Trust calibration experiment — "Measure whether users rely appropriately more on strong evidence and less on weak evidence." | CANDIDATE | |
| 93 | Independent outcome audit — "Evaluate results using criteria and reviewers independent of the system that produced them." | BUILT | forward record (`tv-forward`); D30 monthly outside review (a cadence duty, never done yet) |
| 94 | Falsification planner — "For each design claim, propose the cheapest experiment that could disprove it." | BUILT | `tv_core.decision` (falsifier required), `tv_core.crucible` (six gated phases) |
| 95 | Benchmark contamination check — "Detect overlap between evaluation examples and training, memory, or tuning data where possible." | CANDIDATE | holdouts are pre-registered by hand |
| 96 | A/B test guardrails — "Design an experiment that avoids exposing users to unsafe or irreversible outcomes while comparing workflows." | OUT | no user population |
| 97 | Failure fingerprinting — "Cluster incidents by underlying cause rather than surface wording, and propose new regression tests." | BUILT | `tv_core.errata` CLASSES (every erratum carries a failure class) |
| 98 | Calibration under change — "Track reliability before and after model, prompt, data, or tool changes." | BUILT | `tv_core.drift` (model behavior), `tv_core.environment` drift (packages) |
| 99 | Evaluation coverage map — "Map tests to risks, users, task types, and assumptions; highlight untested areas." | CANDIDATE | |
| 100 | Kill-criterion tracker — "Store predeclared feature kill criteria and compare them with observed pilot results." | BUILT | `tv_core.decision` pre-registration (R1 was refuted on its pre-registered holdout) |

## F. Routing, coordination, and agents

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 101 | Model router — "Route tasks among models using capability, cost, latency, privacy, and validated performance." | OUT | no paid model routing (API keys are Max's open task T9) |
| 102 | Tool router — "Select deterministic tools before AI when they can satisfy the task more cheaply and reliably." | CANDIDATE | a rule in practice, not code |
| 103 | Human escalation router — "Route uncertain or consequential tasks to qualified reviewers based on expertise and workload." | OUT | one reviewer (Max) |
| 104 | Agent role assignment — "Assign agents distinct roles such as proposer, verifier, critic, or synthesizer, with controls against echoing." | CANDIDATE | |
| 105 | Agent diversity measurement — "Measure whether agents differ in models, data, methods, and assumptions before paying for multiple opinions." | CANDIDATE | lineage via `independence` covers results, not agents |
| 106 | Consensus guardrail — "Prevent agreement count from being treated as evidence when agents share sources or failure modes." | BUILT | `certificate.independence` (agreement between dependent results is one result, twice) |
| 107 | Minority report storage — "Preserve well-supported dissenting results and reopen decisions when relevant conditions change." | CANDIDATE | a refuted side of a conflict is kept on the chain, but nothing reopens it |
| 108 | Parallelism threshold — "Estimate when parallel execution saves time after coordination and synthesis costs are included." | CANDIDATE | 4 GB machine makes this real |
| 109 | Queue-aware scheduling — "Choose routes using current queue delay, not just nominal model or tool speed." | CANDIDATE | the tick window is the queue |
| 110 | Fair task allocation — "Distribute work while respecting expertise, capacity, deadlines, and starvation prevention." | OUT | one writer at a time (D44) |
| 111 | Coordination overhead estimator — "Estimate handoff, context-transfer, and review costs before splitting tasks across nodes." | CANDIDATE | |
| 112 | Human question compiler — "Turn a blocker into the smallest clear question that changes the plan, with options and consequences." | CANDIDATE | YOUR_TASKS "Type: ..." lines are the hand-made version |
| 113 | Agent budget allocator — "Allocate a fixed compute or call budget across planning, execution, verification, and challenge." | CANDIDATE | |
| 114 | Challenge-call allocator — "Reserve resources for seeking disconfirming evidence rather than only generating supporting answers." | CANDIDATE | |
| 115 | Agent stop protocol — "Stop redundant agents when their expected information gain falls below coordination and compute cost." | CANDIDATE | |
| 116 | Task handoff packet — "Generate a portable handoff containing goal, progress, evidence, unresolved issues, permissions, and next action." | BUILT | `tv_core.state_packet` (STATE_PACKET.md from records, with handoff and next actions) |
| 117 | Agent memory isolation — "Separate task-specific context from shared memory to reduce contamination and data leakage." | CANDIDATE | clones isolate code; memory is not isolated |
| 118 | Agent tool permissions — "Grant temporary least-privilege tool access per task and revoke it on completion or cancellation." | BUILT | `tv_core.capability` cells (not temporary) |
| 119 | Delegation audit — "Record why a task was delegated, what was shared, what authority was granted, and how the result was checked." | BUILT | `tv_core.agent_log`, `tv_core.capture` |
| 120 | Agent failure containment — "Limit each agent's budget, memory, permissions, and downstream influence." | BUILT | `tv_core.capability` + `tv_core.govern` (one governed door) |

## G. Security, privacy, and governance

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 121 | Prompt-injection boundary — "Treat external content as untrusted data. Implement controls that prevent it from changing system policy or tool permissions." | BUILT | `tv_core.ideas` ingests idea files as DATA; tv-guard hooks (installation pending, Max's T8) |
| 122 | Tool output sanitizer — "Validate and label tool output before it enters prompts, memory, or executable actions." | CANDIDATE | contracts validate data shapes, not tool output text |
| 123 | Poisoned-memory detector — "Detect suspicious memory contributions using provenance, consistency checks, and quarantine—not popularity alone." | BUILT | chain verification (edits raise), anchor witness, speed quarantine (`certificate._too_fast`) |
| 124 | Least-privilege policy engine — "Authorize actions using user, task, tool, data sensitivity, purpose, and expiry." | BUILT | `tv_core.capability` (actor + action; no purpose/expiry) |
| 125 | Permission lease manager — "Issue temporary, purpose-bound permissions and recheck authorization at execution time." | OUT | multi-tenant machinery; the pen is the one lease that matters |
| 126 | Sensitive-data minimizer — "Identify the minimum fields needed for a tool call and redact unrelated data." | CANDIDATE | |
| 127 | Data-flow policy checker — "Reject workflows that send data to destinations disallowed by sensitivity or user policy." | CANDIDATE | e.g. never push `maxwellsPersonalnotes/` or keys |
| 128 | Secure audit log — "Create tamper-evident audit events with sensitive values redacted and retention configured." | BUILT | `tv_core.chain` + `tv_core.anchor` (no redaction: sensitive values are never written) |
| 129 | Deletion propagation verifier — "Trace deletion across stores, indexes, caches, and derived artifacts, then report incomplete removal." | OUT | append-only by design |
| 130 | Sharing-risk analyzer — "Estimate whether a shared result or metadata could reveal sensitive information." | CANDIDATE | a pre-push scan would be the concrete form |
| 131 | Cross-organization boundary — "Implement tenant isolation and explicit sharing contracts for federated collaboration." | OUT | no tenants |
| 132 | Revocation propagation — "Propagate revoked credentials, results, and permissions while handling offline nodes safely." | BUILT | `certificate.refute` → REJECT downstream; `capability.revoke` |
| 133 | Malicious contributor defense — "Limit the impact of a compromised contributor through rate limits, provenance checks, review, and quarantine." | CANDIDATE | |
| 134 | Incident response planner — "Given a suspected poisoned result, identify affected descendants, contain them, notify owners, and support recovery." | BUILT | `relief.blast_radius` (descendants + uses); containment = refute |
| 135 | Privacy-preserving analytics — "Design aggregate network metrics that reveal useful performance trends without exposing individual task content." | OUT | no population to aggregate |
| 136 | Policy simulator — "Preview which workflows change under a proposed privacy, sharing, or verification policy." | BUILT | `relief.simulate` (POLICY is data, so a candidate table can be replayed over every certificate) |
| 137 | Human approval gate — "Require explicit approval for defined actions and ensure the approval screen presents relevant evidence and reversibility." | BUILT | `tv_core.decision` gate; D22 makes real money Max-only |
| 138 | Approval fatigue detector — "Detect approval patterns consistent with rubber-stamping and recommend reducing low-value prompts." | CANDIDATE | |
| 139 | Appeal and correction API — "Implement user challenges, evidence attachments, status tracking, and downstream correction propagation." | BUILT | `certificate.refute` / `conflict` (propagation through assess) |
| 140 | Governance rules engine — "Represent who may publish, amend, challenge, quarantine, or retire shared network artifacts." | BUILT | tv-ledger `ledger/rules.py` + `ledger/sutra.py` (executable rulebook) |

## H. Reliability, recovery, and operations

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 141 | Circuit breaker — "Pause a workflow when error rate, cost, output drift, or data access exceeds configured limits." | CANDIDATE | the tick has no breaker |
| 142 | Safe retry classifier — "Determine whether an operation is safe to retry based on idempotency, side effects, and partial completion." | CANDIDATE | |
| 143 | Idempotency keys — "Implement idempotency for tool calls and explain behavior when the same action is submitted twice." | CANDIDATE | some seeds are idempotent (cadence, fascination), no general key |
| 144 | Rollback planner — "Record changes and generate a rollback plan, distinguishing reversible state from irreversible external effects." | CANDIDATE | git is the rollback for code; pushes are the irreversible step |
| 145 | Graceful degradation — "Define safe fallback behavior when models, tools, networks, or evidence sources are unavailable." | BUILT | shared rule "no single external source is a SPOF" + PARTIAL status; screener network skips |
| 146 | Partial-failure recovery — "Resume a task from verified completed steps without repeating unsafe or costly side effects." | BUILT | chain torn-tail set-aside; `tv_core.land` (patch-id: already-landed commits skipped) |
| 147 | Dependency change impact — "When a model, API, dataset, or policy changes, identify affected workflows and prioritize retesting." | BUILT | `certificate.stale` (transitive) |
| 148 | Version migration test — "Compare old and new dependency behavior on representative cases and surface meaningful semantic differences." | CANDIDATE | `tv_core.environment` detects version drift, does not compare outputs |
| 149 | Service-level objective — "Define reliability objectives for accepted outcomes, latency, recovery, and privacy, with error budgets." | CANDIDATE | |
| 150 | Cost anomaly detector — "Detect unexpected cost increases by task, model, tool, and user while avoiding false alarms from legitimate spikes." | CANDIDATE | tick duration (15-25 min on 4 GB) is the cost worth watching |
| 151 | Task timeout policy — "Choose timeouts by task type and consequence, preserving useful partial results." | CANDIDATE | |
| 152 | Dead-letter queue — "Store repeatedly failing tasks with enough safe diagnostic context for investigation and controlled replay." | CANDIDATE | |
| 153 | Operational runbook generator — "Generate a runbook from workflow dependencies, failure modes, owners, and recovery procedures." | CANDIDATE | runbooks are hand-written (tv-ledger RUNBOOK.md) |
| 154 | Incident blast-radius map — "Trace which users, results, and decisions may be affected by a component failure." | BUILT | `relief.blast_radius` |
| 155 | Recovery rehearsal — "Simulate outages, stale credentials, corrupted memory, and partial writes; verify recovery behavior." | CANDIDATE | the monthly fire drill is a cadence duty, never done |
| 156 | State consistency checker — "Detect disagreement between task state, tool state, audit logs, and user-visible status." | BUILT | `forward/audit.py`; `state_packet verify` (FRESH or not) |
| 157 | Flapping detector — "Identify nodes or tools that alternate rapidly between healthy and failing, and stabilize routing." | CANDIDATE | |
| 158 | Backup and restore test — "Implement backups and prove restoration with periodic automated recovery tests." | CANDIDATE | `tv_core.backup` exists (backup half); restore is not proven, and the E: drive fails writes |
| 159 | Safe shutdown — "Stop new work, settle or checkpoint active tasks, revoke temporary permissions, and preserve accurate status." | BUILT | `tv_core.closure` gate + `writer release` |
| 160 | Operational complexity report — "Estimate service count, maintenance burden, failure modes, and required on-call skills for the proposed design." | BUILT | `tv_core.organism` (health from the record), `tv_core.rent` (guards billed against evidence) |

## I. Incentives, economics, and network effects

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 161 | Contribution value estimator — "Estimate contribution usefulness from reuse, corrections, reliability, and maintenance—not popularity alone." | CANDIDATE | savings + producers could be joined per producer |
| 162 | Maintenance credit — "Design a contribution system that recognizes updates, limitations, and failure reports." | CANDIDATE | |
| 163 | Free-rider analysis — "Model incentives for sharing useful workflows without requiring disclosure of sensitive information." | OUT | no community |
| 164 | Reputation gaming test — "Identify ways contributors could manipulate reputation and design robust countermeasures." | OUT | no reputation system (by choice: measured records instead) |
| 165 | Reuse externality tracker — "Track who benefits from a shared artifact and who bears verification, maintenance, and correction costs." | CANDIDATE | |
| 166 | Shared-work compensation model — "Compare nonfinancial recognition, reciprocal access, and direct compensation for network contributions." | OUT | no contributors to pay |
| 167 | Network growth simulator — "Simulate how quality, participation, moderation cost, and privacy risk change as the network grows." | OUT | no growth path today |
| 168 | Contribution admission policy — "Set thresholds for publishing, limited trial, broad reuse, and retirement of shared artifacts." | CANDIDATE | `ideas/` inbox → ingest is the hand version |
| 169 | Knowledge commons health metrics — "Measure diversity, correction rate, concentration of ownership, stale content, and contributor burden." | OUT | no commons |
| 170 | Vendor lock-in detector — "Identify workflows dependent on proprietary models, formats, tools, or identity providers and estimate migration cost." | CANDIDATE | TradingView exports and Claude are the lock-ins worth listing |

## J. Product, interface, and deployment

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 171 | Reuse receipt UI — "Design a compact interface explaining what was reused, why it applies, what was checked, and what remains uncertain." | BUILT | `relief.why_not` + `Assessment.line()` |
| 172 | Evidence inspection UI — "Build an interface that lets users inspect claim-level evidence and provenance without requiring graph expertise." | CANDIDATE | |
| 173 | Uncertainty display — "Design a UI that distinguishes known, inferred, disputed, stale, and missing information without a misleading single score." | BUILT | `Assessment.line()` prints the separate facts; `certificate shelf` lists OPEN / RULED_OUT |
| 174 | Reversibility preview — "Before an action, show what can be undone, what cannot, and the required approval." | OUT | the system takes no external actions (D22, D1) |
| 175 | Effort receipt UI — "Summarize user input, review, correction, waiting, and system work after a task." | CANDIDATE | |
| 176 | Policy preview UI — "Show how changing a user or organization policy affects routing, sharing, verification, and retention." | BUILT | `relief.simulate` |
| 177 | Accessibility audit — "Review the workflow for cognitive load, screen-reader support, language clarity, and alternative interaction modes." | CANDIDATE | |
| 178 | Offline mode — "Implement a limited offline workflow with explicit stale-data labeling and safe synchronization." | BUILT | local-first by construction; network-dependent steps report what was skipped |
| 179 | Import/export format — "Define a portable format for tasks, results, provenance, permissions, and verification history." | BUILT | `relief.passport` / `check_passport` |
| 180 | Migration assistant — "Import existing workflows or knowledge while preserving source attribution and flagging missing metadata." | CANDIDATE | `tv_core.ideas` ingest is the closest |
| 181 | First-use onboarding — "Create onboarding that explains data handling, permissions, verification, and user control without overwhelming users." | CANDIDATE | |
| 182 | Shadow deployment — "Run the system alongside the current workflow without taking action, then compare recommendations and effort." | BUILT | `tv-forward` (records forward signals hourly, takes no action) |
| 183 | Pilot selection algorithm — "Rank candidate workflows for a pilot based on repetition, measurable outcomes, risk, and data availability." | CANDIDATE | |
| 184 | Feature flag strategy — "Roll out network capabilities gradually by user, workflow, and risk tier, with immediate rollback." | OUT | one user; git is the flag |
| 185 | User feedback triage — "Classify feedback into correctness, applicability, privacy, usability, and coordination issues, then route it to owners." | CANDIDATE | |
| 186 | System retirement plan — "Design export, shutdown, data deletion, and workflow handoff so users are not trapped in the network." | CANDIDATE | |

## K. Meta-algorithms and code-generation controls

| # | Prompt | Status | Where / why |
|---|---|---|---|
| 187 | Design-to-code plan — "Convert this algorithm specification into modules, interfaces, data structures, tests, and staged implementation tasks before writing code." | BUILT | lace-cycle skill |
| 188 | Assumption-first coding — "Before implementation, list ambiguities that could change the algorithm. State reasonable defaults and isolate them in configuration." | BUILT | code-cage PLAIN / BURNED step; constants named at module top |
| 189 | Reference implementation — "Write a simple, readable reference implementation first. Optimize only after defining correctness tests and benchmarks." | BUILT | code-cage RENT (ship the plain version if the cage is not clearer) |
| 190 | Property-based tests — "Generate property-based tests for invariants, boundary conditions, malformed inputs, and random task graphs." | CANDIDATE | seeded random tests exist; no property-based library pinned |
| 191 | Metamorphic tests — "Create metamorphic tests for cases where changing irrelevant metadata should not change the algorithm's decision." | CANDIDATE | shuffled-order tests in gates are one instance |
| 192 | Adversarial test generator — "Generate hostile and edge-case inputs for this algorithm, including duplicated evidence, stale versions, and permission changes." | BUILT | `tv_core.mutate` (planted bugs, survivors reported) |
| 193 | Deterministic replay — "Make algorithm decisions replayable from a seed, versioned inputs, and recorded policy, while excluding secrets from logs." | BUILT | seeded harness; `tv_core.fingerprint` (environment capsule per run) |
| 194 | Explainable decision trace — "Return a structured trace showing inputs, constraints, candidate actions, rejected options, and final reason." | BUILT | `certificate.Assessment` (facts + first matching POLICY row + reason) |
| 195 | Algorithm complexity review — "Analyze time, memory, network, and human-review complexity. Identify likely bottlenecks and safe simplifications." | BUILT | code-cage `scripts/cage_receipt.py` (longest fn, depth, net lines) |
| 196 | Security review of generated code — "Review this implementation for injection, authorization, data leakage, unsafe retries, and insecure defaults." | CANDIDATE | |
| 197 | Concurrency review — "Find race conditions, duplicate execution, inconsistent state, and cancellation bugs in this distributed algorithm." | CANDIDATE | chain locks exist; no review tool |
| 198 | API contract tests — "Generate contract tests for inputs, outputs, errors, version compatibility, and permission failures." | BUILT | `tv_core.contracts` (+ CONTRACTS.md generated from it) |
| 199 | Benchmark harness — "Build a reproducible benchmark comparing this algorithm with a simple baseline across normal, adversarial, and shifted data." | CANDIDATE | the trial (83) is the first instance |
| 200 | Code-change impact review — "For this proposed code change, identify affected invariants, tests, policies, stored data, and downstream workflows." | CANDIDATE | `certificate.stale` does it for results, not for code changes |

## Tally (2026-10-10)

BUILT 82 (13 landed 2026-10-10: tv-core 223cd16) · BUILDING 0 · CANDIDATE 85 · OUT 33 · total 200 (counted from the table, not estimated).
Recount after every landing; a BUILDING row becomes BUILT only when its tests are registered and `check_all` passed.
