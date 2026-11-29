# Prompt 20 - The computer-science lens

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). The abstractions already in code
> are the place to start: the chain entry (`tv_core.chain`: kind, canonical body, hash link; append-only; sealed
> segments), the certificate (`tv_core.certificate`: CERT / REFUTED / CONFLICT / USE, the POLICY table, `assess` as
> a pure function of the chain and the files), the contract (`tv_core.contracts`), the pen (`tv_core.writer`). For
> "formal behaviour", say which properties are PROVED (by construction), TESTED (name the test id in `tests.json`),
> MONITORED (name the lens), or only POLICY. "Do not claim code was executed unless it was" - and every number comes
> from a file or tool result in this session. First use case: Autotrade's own research loop (screener/backtest/gate
> certificates, the forward record, the Tries Log); accepted outcome = survives the pre-registered gate and later
> forward evidence. D22 / D1 / D44 hold. Read and update `../../design_state.md`.

## PURPOSE

Explore, design, and—when justified—implement a computer system that helps people and organizations accomplish valuable work with less total effort.

Treat this as a computer science problem, not merely a product brainstorm. Investigate the system's abstractions, semantics, algorithms, state, information flow, distributed behavior, computational costs, failure modes, and relationship to human goals.

The system may connect people, agents, software tools, data, and organizations. It may coordinate tasks, reuse prior work, preserve evidence, route requests, verify results, and learn from corrections. It may also recompute, forget, ask, wait, refuse, or do nothing.

Do not assume that a network, AI, agent, database, or new abstraction is necessary. The correct result may be a small program, a protocol, a process change, or no intervention.

Use this hypothesis as a starting point, not a conclusion:

> A useful system finds a low-cost, safe, and understandable path to an accepted outcome; it reuses work only when the reuse is justified, spends verification where it can change a decision, and keeps complexity only when it earns its maintenance cost.

---

## 1. THINK LIKE A COMPUTER SCIENTIST

Analyze the problem through several complementary lenses:

- **Abstraction:** What entities and operations should the system expose? What should it hide?
- **Semantics:** What does each operation mean? What guarantees does it provide?
- **Algorithms:** How are plans, routes, matches, and decisions computed?
- **Data structures:** What must be represented, indexed, versioned, and queried?
- **Complexity:** What are the time, space, network, and human-attention costs?
- **Distributed systems:** What happens under delay, partial failure, duplication, partition, and inconsistent state?
- **Programming languages:** Can types, contracts, capabilities, or effect systems prevent invalid actions?
- **Information theory:** What information is preserved, lost, compressed, or leaked?
- **Security:** Who can act, what can they access, and how are boundaries enforced?
- **Human-computer interaction:** What can users understand, control, challenge, and recover from?
- **Scientific method:** What evidence would establish that the system works?
- **Economics and organizations:** Who benefits, who pays, and where does work move?

Do not let any one lens dominate by default. State when two lenses suggest conflicting designs.

---

## 2. DEFINE THE PROBLEM BEFORE DESIGNING THE SYSTEM

Describe:
- the intended users and affected parties;
- the outcome they need;
- how they currently achieve it;
- what makes the current process costly or unreliable;
- which parts are computational, informational, organizational, or human;
- what "accepted outcome" means;
- who has authority to accept it.

Count effort broadly:
- computation and model use;
- tools and APIs;
- elapsed time and waiting;
- human attention and context switching;
- clarification, review, correction, and recovery;
- coordination and handoffs;
- maintenance and operations;
- privacy, security, and governance;
- future costs from lock-in, brittle assumptions, or complexity.

Distinguish effort removed from effort shifted to users, reviewers, operators, or future maintainers.

List the assumptions that could change the design. For each, state how to test it cheaply.

Ask whether a simpler alternative can solve the real problem:
- a script;
- a better interface;
- a deterministic algorithm;
- a database or search system;
- a workflow change;
- a human process improvement;
- or doing nothing.

---

## 3. EXPLORE COMPETING COMPUTATIONAL MODELS

Develop at least six substantially different approaches, including:
- a non-AI baseline;
- a local, single-user tool;
- a centralized service;
- a federated system;
- a workflow or task-graph system;
- an evidence and provenance system;
- a human-coordination system;
- a hybrid only if its components have clear reasons to coexist.

For each approach, specify:
- its core abstraction;
- what state it owns;
- what operations it supports;
- its trust and authority model;
- its computational and operational costs;
- what it can guarantee;
- what it cannot guarantee;
- its failure modes;
- what evidence would justify choosing it.

Do not combine every interesting feature into one architecture.

---

## 4. SEARCH FOR USEFUL ABSTRACTIONS

Explore candidate primitives such as:
- task;
- intent contract;
- claim;
- evidence;
- method;
- result;
- dependency;
- permission;
- policy;
- capability;
- decision;
- correction;
- invalidation;
- memory;
- workflow;
- transaction;
- audit event.

For each primitive, ask:
- Is it a real concept in the problem domain or merely an implementation convenience?
- What invariants should it enforce?
- What invalid states should be unrepresentable?
- What information does it need?
- Who owns it?
- How does it change over time?
- What is its lifecycle?
- Can it be composed with other primitives?
- Does it create unwanted coupling?

Propose types, interfaces, schemas, or algebraic data types where useful. Explain why the chosen representation is preferable to alternatives.

---

## 5. DESIGN ALGORITHMS, NOT JUST FEATURES

Generate at least 30 distinct algorithmic ideas (check `18_algorithm_prompt_bank.md` first: do not re-propose a BUILT one as new). Include mechanisms for:
- task decomposition and recombination;
- capability and permission-aware routing;
- reuse versus recomputation;
- retrieval and abstention;
- evidence lineage and dependence;
- verification allocation;
- uncertainty propagation;
- value-of-information decisions;
- scheduling and queueing;
- memory expiry and deletion;
- conflict preservation;
- failure containment;
- recovery and rollback;
- detecting hidden human labor;
- measuring total cost per accepted outcome.

Include at least six counterintuitive algorithms, such as:
- recomputing instead of reusing;
- retaining less information to improve reliability;
- reducing parallelism;
- asking a human instead of inferring;
- preserving disagreement instead of selecting a winner;
- stopping while uncertainty remains;
- refusing to share a result;
- delaying an irreversible action.

For every algorithm, specify:
1. Inputs and outputs.
2. Core mechanism.
3. Invariants.
4. Assumptions.
5. Time, space, and network complexity where meaningful.
6. Failure cases.
7. Security and privacy implications.
8. A simple baseline to compare against.
9. Tests that could falsify its value.

Do not invent precision where empirical data is unavailable.

---

## 6. FORMALIZE THE SYSTEM'S BEHAVIOR

For important operations, define:
- preconditions;
- postconditions;
- invariants;
- side effects;
- failure behavior;
- permissions required;
- reversibility;
- observable evidence.

Use contracts, state machines, temporal properties, or pseudocode where appropriate.

Consider properties such as:
- unauthorized actions never execute;
- cancelled tasks do not falsely report rollback;
- deleted content is not silently retrieved;
- a result cannot be reused outside its declared scope without a new check;
- duplicate requests do not cause duplicate external actions;
- corrections reach dependent results;
- uncertainty is not erased by summarization;
- one compromised node cannot control the whole network.

State which properties can be proved, tested, monitored, or only supported by policy and process.

---

## 7. DESIGN FOR DISTRIBUTED REALITY

If the system has multiple nodes, specify:
- topology;
- identity and membership;
- discovery;
- message formats;
- version negotiation;
- permissions;
- synchronization;
- consistency model;
- conflict resolution;
- retries;
- cancellation;
- partition behavior;
- duplicate delivery;
- node failure;
- revocation;
- auditability;
- interoperability.

Explain what happens when:
- the network is unavailable;
- two nodes disagree;
- an update arrives late;
- a tool partially completes;
- a permission is revoked mid-task;
- a result is corrected after propagation;
- a node reconnects with stale state.

Do not use "eventual consistency," "federated," or "peer-to-peer" as substitutes for an actual consistency or governance design. (Autotrade's honest answer to most of this section: one writer at a time, git as the merge, the anchor witness as the outside check - say where that stops being enough.)

---

## 8. REPRESENT KNOWLEDGE WITHOUT CONFUSING IT WITH TRUTH

Design a data model that keeps separate:
- content;
- source;
- method;
- provenance;
- evidence quality;
- evidence independence;
- scope;
- freshness;
- applicability;
- reproducibility;
- operational reliability;
- permission to reuse;
- uncertainty;
- user acceptance.

Represent claims as typed objects when useful: observation, measurement, quotation, estimate, inference, interpretation, prediction, preference, recommendation, or decision.

Track lineage so that copied claims do not appear to have independent support. Preserve disagreements and explain what evidence or experiment could resolve them.

Treat reproducibility as evidence about a process, not proof of correctness.

---

## 9. DESIGN REUSE AND MEMORY AS COMPUTATIONAL POLICIES

For each candidate result, choose among:
- reuse;
- reuse after a targeted check;
- adapt;
- recompute;
- gather new evidence;
- ask a person;
- abstain.

Base the choice on:
- semantic scope;
- task similarity;
- freshness;
- version;
- source lineage;
- uncertainty;
- consequence;
- reversibility;
- permission;
- expected cost;
- expected value of new information.

Design memory with:
- purpose;
- access control;
- provenance;
- retention;
- expiry;
- invalidation;
- correction;
- deletion;
- export;
- maintenance cost.

Explain what should not be remembered, when forgetting improves the system, and how downstream results are handled when source material is deleted or invalidated.

---

## 10. DESIGN VERIFICATION AND UNCERTAINTY

Allocate verification according to consequence, uncertainty, reversibility, and the chance that a check changes the decision.

Prefer the smallest useful check over indiscriminate checking. Explain:
- when independent verification is genuinely independent;
- how to detect shared evidence or shared failure modes;
- how to preserve uncertainty in summaries;
- when to ask a person;
- when to accept a known limitation;
- when to stop investigating.

Define how the system distinguishes:
- confidence from evidence;
- agreement from independence;
- reproducibility from correctness;
- model capability from authorization;
- uncertainty from ignorance;
- a refusal from a failure.

---

## 11. DESIGN SECURITY, PRIVACY, AND AUTHORITY

Create a threat model covering:
- malicious inputs and prompt injection;
- poisoned memory;
- compromised tools or nodes;
- forged provenance;
- privacy leakage;
- cross-organization exposure;
- correlated errors;
- credential theft;
- unsafe retries;
- reputation manipulation;
- unauthorized actions;
- denial of service.

For each threat, describe attack path, impact, detection, containment, recovery, and residual risk.

Specify:
- least privilege;
- task-scoped permissions;
- temporary access;
- revocation;
- data minimization;
- purpose limitation;
- retention and deletion;
- local-first options;
- audit logs;
- human approval;
- appeal and correction paths.

State who is authorized to make each consequential decision. Do not imply human approval where none occurred.

---

## 12. DESIGN FAILURE HANDLING AS A FIRST-CLASS FEATURE

Assume:
- tools fail;
- models drift;
- evidence becomes stale;
- nodes disconnect;
- tasks partially complete;
- users change their minds;
- permissions expire;
- results are wrong;
- costs spike;
- shared memory is poisoned;
- downstream work depends on invalidated results.

Design:
- containment boundaries;
- circuit breakers;
- quarantine;
- safe retries;
- idempotency;
- cancellation;
- rollback;
- partial-completion states;
- recovery;
- incident ownership;
- downstream impact analysis;
- regression tests.

For each failure, explain how it is detected, limited, repaired, and communicated.

---

## 13. EVALUATE THE SYSTEM SCIENTIFICALLY

Choose a narrow, measurable first use case. Define a baseline before building.

Measure:
- total cost per accepted outcome;
- correctness and quality;
- compute and tool cost;
- elapsed time and waiting;
- user and reviewer effort;
- correction and recovery;
- inappropriate reuse;
- unnecessary recomputation;
- stale-result failures;
- maintenance burden;
- privacy and security incidents;
- trust calibration;
- distribution of benefits and costs.

Compare the proposed system against:
- the existing workflow;
- a simple tool;
- fresh recomputation;
- a human process improvement;
- no intervention.

Design controlled, shadow-mode, adversarial, and distribution-shift tests where appropriate. Identify confounders and limits of generalization.

For every major claim, state:
- supporting evidence;
- contrary evidence;
- falsifying result;
- cheapest credible experiment;
- predeclared success and kill criteria.

---

## 14. IMPLEMENT IN THE SMALLEST RESPONSIBLE WAY

Propose staged development:
1. problem observation;
2. manual or offline experiment;
3. simple reference implementation;
4. tests and evaluation harness;
5. shadow deployment;
6. limited pilot;
7. carefully bounded automation;
8. optional sharing or federation.

For each stage, specify:
- what to build;
- what not to build;
- what can be hardcoded;
- what must be secure from the start;
- what requires human approval;
- how to roll back;
- what evidence permits the next stage.

When generating code:
- state assumptions first;
- provide clear interfaces and types;
- implement the simplest correct version;
- include unit, property-based, adversarial, and integration tests as appropriate;
- analyze complexity;
- review concurrency and authorization;
- identify unverified behavior;
- do not claim code was executed unless it was.

---

## 15. CHALLENGE THE DESIGN

Make the strongest case that the recommended system should not be built.

Compare it with:
- a script;
- a database;
- a search system;
- a workflow engine;
- a standard agent framework;
- a human process change;
- doing nothing.

Then remove at least half of the proposed components. Explain what remains valuable, what breaks, and whether the added complexity earns its cost.

Identify which ideas are:
- established engineering practice;
- plausible adaptation;
- research question;
- speculative invention;
- likely prior art;
- genuinely uncertain in novelty.

---

## 16. FINAL OUTPUT

Present the work in this order:

1. **Core insight:** What is the actual computer science problem?
2. **Problem model:** Users, outcomes, current process, and assumptions.
3. **Alternatives:** Competing architectures, including no-network options.
4. **Candidate abstractions:** Types, operations, and invariants.
5. **Algorithm ideas:** At least 30, with mechanisms and tests.
6. **Recommended design:** Architecture diagram and data flow.
7. **Formal behavior:** Contracts, state machines, and guarantees.
8. **Distributed design:** Consistency, failure, and protocol decisions.
9. **Knowledge and reuse:** Provenance, memory, verification, and uncertainty.
10. **Security and governance:** Threat model, authority, and privacy.
11. **Evaluation:** Baselines, metrics, experiments, and kill criteria.
12. **Implementation plan:** Smallest responsible prototype and staged rollout.
13. **Strongest objection:** Why this design may be unnecessary or wrong.
14. **Recommendation:** Three best next actions and the most important unresolved question.

Keep the response rigorous and readable. Use diagrams, tables, schemas, and pseudocode where they clarify the design. Avoid repeating the same idea under different names.

---

## 17. ITERATIVE DESIGN STATE

At the end, maintain a concise state (in `../../design_state.md`):
- best current hypothesis;
- strongest competing approach;
- assumptions most likely to be false;
- unresolved technical questions;
- highest-value experiments;
- ideas rejected and why;
- risks not yet addressed;
- changes since the previous iteration.

On follow-up:
- do not repeat the previous response;
- update the state with new evidence;
- explore the most consequential uncertainty first;
- revisit conclusions when assumptions change;
- do not regenerate rejected ideas without a reason;
- distinguish a new mechanism from a renamed familiar one;
- stop exploring a branch when its expected learning value is low.

## STANDARD OF SUCCESS

A strong result is not the largest architecture or the most futuristic description.

It is a system whose abstractions are coherent, whose algorithms can be tested, whose guarantees are honest, whose failures are containable, whose costs include human and maintenance effort, and whose smallest prototype can teach us whether the system deserves to exist.
