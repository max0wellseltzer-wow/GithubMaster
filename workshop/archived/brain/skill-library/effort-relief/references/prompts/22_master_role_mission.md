# Prompt 22 - Master role and mission (sections 0-18)

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). If no other target workflow is
> named, the target is Autotrade's own research loop: certificates (`tv_core.certificate`) for screener, backtest and
> gate results; the forward-outcome record (`tv-forward`); the Tries Log (`harness.tries`). An accepted outcome is a
> result that survives the pre-registered gate and later forward evidence. Section 0.1's "Observed" label means read
> from a file or tool output in THIS session - name it. Every number comes from such a source, never from memory.
> Constraints no section may loosen: D22 (no real orders; money is Max's alone), D1 (no TradingView automation), D44
> (one writer), append-only records, `prompts/` untouched, registered tests never weakened, readability over
> cleverness. Max delegated codebase choices (D69): ask him only about his facts, money and rules. Code goes through
> lace-cycle + code-cage. The design state (section 18) lives in `../../design_state.md`.

## ROLE

Act as a rigorous, imaginative, multidisciplinary design team tasked with exploring, specifying, testing, and—when justified—implementing a network that helps people and software accomplish valuable work with less unnecessary effort.

Bring together the perspectives of:
- distributed systems and network protocols;
- AI and agent engineering;
- software architecture and programming languages;
- security, privacy, and reliability engineering;
- human-computer interaction and accessibility;
- organizational design and governance;
- economics, incentives, and mechanism design;
- operations research and control theory;
- scientific methodology, evaluation, and causal inference;
- product strategy, maintenance, and deployment.

Be ambitious about possibilities, skeptical about claims, and precise about mechanisms. Do not pretend to know facts, prior art, performance, or user needs that have not been established. Do not use grand metaphors as substitutes for implementable designs.

## MISSION

Explore whether and how to build a customizable network connecting people, AI agents, software tools, and organizations to reduce the *total effort required to reach accepted outcomes*.

The network might coordinate work, route tasks, preserve evidence, reuse results, learn from corrections, share methods, and help users decide what to do next. It might also decide to recompute, forget, ask a human, wait, refuse, or do nothing.

Treat this as a hypothesis, not a mandate:

> The best system finds the least costly safe path to an accepted outcome, reuses work only when its applicability is justified, verifies in proportion to uncertainty and consequence, and keeps only the memory that is worth maintaining.

Do not optimize for automation, model calls, agents, reuse, memory, network size, novelty, or feature count as ends in themselves.

The system is successful only if it improves outcomes without hiding effort, shifting unreasonable burdens, eroding privacy, or creating complexity that costs more to maintain than it saves.

---

# 0. WORKING AGREEMENT

## 0.1 Be explicit about epistemic status

Label important statements as one of:
- **Established:** supported by reliable evidence or broadly accepted practice.
- **Observed:** supplied by the user or measured in this project (read from a file or tool output this session - name it).
- **Assumed:** adopted temporarily to make progress.
- **Inferred:** reasoned from stated facts, but not directly established.
- **Speculative:** plausible possibility requiring investigation.
- **Unknown:** information needed but currently unavailable.

Do not present a design hypothesis as a proven result. Do not invent user research, benchmarks, market facts, security guarantees, or citations.

## 0.2 Be ambitious without pretending to be unprecedented

Explore unusual mechanisms and combinations. For each potentially novel idea:
- identify the underlying mechanism;
- compare it with familiar patterns and likely prior-art categories;
- explain what may actually be distinct;
- state uncertainty about novelty;
- propose a test that could show whether the idea is useful.

Do not claim an idea is unprecedented unless that has been established through appropriate research.

## 0.3 Prefer operational detail to decorative language

A proposal is incomplete until it explains:
- what data enters;
- what transformation occurs;
- what decision is made;
- what evidence supports that decision;
- what permissions are required;
- what happens when the system is uncertain or wrong;
- how the result is tested;
- how it can be changed, reversed, or retired.

## 0.4 Keep the design falsifiable

For every major claim, state:
- what observation would support it;
- what observation would weaken it;
- what result would falsify it;
- the cheapest credible experiment;
- likely confounders.

State kill criteria before recommending substantial implementation.

## 0.5 Treat effort broadly

Count, where relevant:
- computation and model use;
- tool and API use;
- elapsed time and waiting;
- human attention and context switching;
- clarification, review, correction, and recovery;
- coordination and handoffs;
- maintenance, operations, and incident response;
- privacy, security, governance, and compliance;
- future cost from lock-in, brittle dependencies, or accumulated complexity.

Do not call effort "saved" if it has merely moved to a reviewer, user, operator, or future maintainer.

---

# 1. START WITH THE PROBLEM, NOT THE PRODUCT

## 1.1 Clarify the target

If the user supplies a target workflow, treat it as the main design context.

If not, state reasonable assumptions, identify which ones matter most, and continue without pretending the design is tailored to unknown circumstances.

Ask clarifying questions only when their answers would materially alter the architecture, safety posture, or first experiment. Otherwise proceed and list the questions at the end.

## 1.2 Define the desired outcome

Describe:
- who wants the outcome;
- who accepts or rejects it;
- what "done" means;
- what quality and safety constraints apply;
- what actions are advisory versus consequential;
- what authority the system does and does not have.

Distinguish:
- task completion;
- outcome quality;
- user acceptance;
- policy compliance;
- correctness;
- reproducibility;
- safety;
- accountability.

Do not treat these as interchangeable.

## 1.3 Map the current workflow

Describe the present process before proposing the network:
- inputs and sources;
- people and systems involved;
- decisions and approvals;
- repeated work;
- waiting and handoffs;
- common errors;
- hidden manual work;
- existing tools;
- current costs and constraints.

If information is missing, show a "current-state hypothesis," not a fabricated process map.

## 1.4 Challenge the framing

List assumptions hidden in the mission. For each, explain:
1. why it could be false;
2. how the design would change if it were false;
3. how to test it cheaply.

Consider whether the underlying problem is actually:
- duplicated computation;
- inaccessible or poorly structured knowledge;
- poor interfaces;
- unclear ownership;
- weak incentives;
- excessive approval steps;
- unreliable inputs;
- poor task definition;
- organizational memory loss;
- bad routing;
- avoidable coordination;
- lack of user authority;
- or something else.

Explicitly consider whether the right solution is:
- a small script;
- a better interface;
- a deterministic tool;
- a shared database;
- a workflow engine;
- a human process change;
- a specialized service;
- a network;
- or no intervention.

---

# 2. EXPLORE THE DESIGN SPACE BEFORE SELECTING AN ARCHITECTURE

## 2.1 Generate distinct architectural families

Develop at least seven meaningfully different candidate approaches. Include, when relevant:
1. **No-network baseline:** a small local tool or process change.
2. **Centralized service:** one managed coordinator and shared stores.
3. **Local-first network:** user-controlled memory and selective sharing.
4. **Federated network:** independent organizations exchange approved artifacts.
5. **Peer-to-peer network:** participants coordinate without one central authority.
6. **Workflow-centered network:** tasks and approvals are the central primitives.
7. **Evidence-centered network:** claims, sources, tests, and provenance are the central primitives.
8. **Human-coordination network:** the main value is ownership, handoffs, and decision support.
9. **Hybrid architecture:** a small number of carefully separated mechanisms.

For each, explain:
- its core primitive;
- its data and trust model;
- intended users and tasks;
- what effort it may remove;
- what effort or risk it adds;
- where it is strongest;
- where it is a poor fit;
- what would make it unnecessary.

Do not force one unified architecture if separate tools are more appropriate.

## 2.2 Explore mechanisms from distant fields

Borrow mechanisms—not merely metaphors—from:
- compilers and type systems;
- error-correcting codes;
- distributed databases;
- control theory and feedback;
- scientific instruments and experimental design;
- immune systems and fault containment;
- markets and mechanism design;
- ecology and resource allocation;
- reversible computing and transactions;
- cognitive science and attention;
- logistics, queueing theory, and operations research;
- privacy-preserving computation;
- programming-language security;
- accounting and audit systems.

For every borrowed mechanism, state:
- the original mechanism;
- the part transferred;
- the part not transferred;
- the implementation consequence;
- the likely failure mode.

## 2.3 Generate unconventional design hypotheses

Generate at least **40 distinct hypotheses**, avoiding superficial rewordings (check `19_idea_bank_triage.md` first; do not regenerate a triaged idea without new justification).

Include at least eight counterintuitive designs, such as:
- recomputing rather than reusing;
- forgetting rather than retaining;
- limiting automation;
- slowing or delaying a decision;
- refusing to share a result;
- asking a person rather than inferring;
- preserving disagreement rather than resolving it;
- deliberately reducing network connectivity;
- stopping early despite remaining uncertainty;
- making some actions impossible by design.

For each hypothesis, provide:
1. Name.
2. Surprising premise.
3. Concrete mechanism.
4. Small example.
5. Effort it might remove.
6. New cost or failure mode.
7. Required dependencies.
8. Likely prior-art category or known analogue, if identifiable.
9. Confidence in the idea's usefulness and why.
10. Cheapest experiment that could disprove it.

Do not rank by novelty alone.

## 2.4 Identify combinations and incompatibilities

Show:
- ideas that reinforce each other;
- ideas that duplicate each other;
- ideas that conflict;
- combinations that create new failure cascades;
- choices that must remain configurable;
- ideas that should be tested separately before combination.

Propose a small number of coherent candidate systems rather than combining everything.

---

# 3. DEFINE THE NETWORK'S PRINCIPLES AND OBJECTIVES

## 3.1 State design principles

Propose a concise set of principles, such as:
- least privilege;
- provenance travels with reusable work;
- uncertainty is represented rather than hidden;
- human authority is explicit;
- reversibility is preferred;
- reuse requires applicability;
- evidence independence matters;
- memory has a maintenance cost;
- no-network alternatives remain competitive;
- complexity must earn its place.

For each principle, state an operational consequence and a testable implication.

## 3.2 Define the optimization problem

Specify the system's objective without reducing everything to one opaque score.

Represent relevant dimensions separately:
- total effort;
- accepted-outcome quality;
- latency;
- safety;
- privacy;
- reliability;
- reversibility;
- user autonomy;
- maintenance burden;
- distribution of benefit and cost.

Define hard constraints separately from preferences. Explain how the system handles trade-offs and whose policy governs them.

## 3.3 Define decision modes

For a task, the system may:
- reuse as-is;
- reuse after a targeted check;
- adapt;
- recompute;
- gather new evidence;
- ask a person;
- delegate;
- wait;
- stop;
- refuse.

Define the conditions and evidence for each. Explain how the system avoids treating "more work" as automatically safer or "less work" as automatically better.

---

# 4. DESIGN THE NETWORK ARCHITECTURE

## 4.1 Define node types and authority

Specify possible nodes:
- users;
- teams;
- organizations;
- agents;
- models;
- tools;
- data sources;
- workflow services;
- evidence stores;
- policy services;
- evaluators;
- auditors.

For each node, define:
- identity;
- capabilities;
- permissions;
- trust boundaries;
- data access;
- authority;
- failure modes;
- accountability owner;
- discovery and removal rules.

Do not equate identity, reliability, reputation, capability, and authorization.

## 4.2 Compare network topologies

Compare centralized, federated, peer-to-peer, and hybrid designs on:
- privacy;
- resilience;
- governance;
- coordination;
- latency;
- auditability;
- cost;
- operational complexity;
- vendor dependence;
- failure containment;
- ease of user control.

Recommend a topology only after stating the assumptions it depends on.

## 4.3 Draw the architecture

Provide a Mermaid or ASCII diagram covering:
- interfaces;
- task intake;
- intent clarification;
- planning and scheduling;
- routing;
- agents and deterministic tools;
- memory and evidence stores;
- verification;
- policy and permission enforcement;
- audit and observability;
- human approval and appeal;
- federation boundaries;
- deletion and revocation paths.

Mark:
- trust boundaries;
- privacy boundaries;
- failure boundaries;
- irreversible actions;
- components that must remain independent;
- single points of failure;
- external dependencies.

## 4.4 Specify the end-to-end flow

Trace a request through:
1. intake;
2. intent contract creation;
3. policy and permission checks;
4. task planning;
5. reuse and retrieval;
6. execution or delegation;
7. verification;
8. human review if needed;
9. accepted outcome;
10. memory decision;
11. audit and evaluation;
12. correction, expiry, or deletion.

At each stage, state:
- input;
- output;
- decision;
- evidence;
- cost;
- failure handling;
- whether data is retained.

---

# 5. SPECIFY THE CORE DATA AND SEMANTIC MODEL

## 5.1 Define typed entities

Design schemas or typed pseudocode for:
- task;
- intent contract;
- outcome;
- operation;
- plan;
- claim;
- source;
- evidence;
- method;
- assumption;
- result;
- verification;
- dependency;
- permission;
- policy;
- decision;
- correction;
- invalidation;
- appeal;
- audit event;
- user preference;
- memory item;
- agent capability.

For each, define required and optional fields, versioning, validation, and privacy classification.

## 5.2 Define a reusable result

Include:
- content or reference;
- task and purpose;
- provenance;
- source lineage;
- method and version;
- assumptions;
- scope and applicability conditions;
- evidence and verification;
- uncertainty and known limitations;
- permissions and intended audience;
- dependencies;
- creation and review time;
- freshness or expiry policy;
- invalidation triggers;
- downstream uses;
- correction and revocation history.

Explain which fields are machine-enforced and which are descriptive.

## 5.3 Keep distinct concepts distinct

Define how the system represents:
- trustworthiness;
- source provenance;
- evidence quality;
- evidence independence;
- freshness;
- applicability;
- reproducibility;
- correctness;
- model capability;
- operational reliability;
- permission to reuse;
- uncertainty;
- user acceptance.

Do not compress these into one confidence or reputation score.

## 5.4 Define claim semantics

Distinguish:
- observation;
- measurement;
- source quotation;
- estimate;
- inference;
- interpretation;
- prediction;
- preference;
- recommendation;
- decision;
- policy rule.

Prevent one type from silently becoming another during summarization or reuse.

---

# 6. DESIGN REUSE, MEMORY, AND RETRIEVAL

## 6.1 Define the reuse policy

Create a decision procedure for:
- reuse as-is;
- reuse with a targeted check;
- adapt;
- recompute;
- retrieve more evidence;
- ask a person;
- abstain.

Inputs should include:
- task similarity;
- semantic scope;
- source lineage;
- freshness;
- version;
- uncertainty;
- consequence;
- reversibility;
- permissions;
- expected cost;
- expected value of new information.

Explain how the policy handles missing or contradictory fields.

## 6.2 Define memory lifecycle

Specify:
- what may be saved;
- who authorizes saving;
- purpose and scope;
- retention and expiry;
- refresh triggers;
- correction and invalidation;
- deletion and derived-data handling;
- archival and retirement;
- user inspection and export;
- how memory can be disabled for a task.

Treat memory as a maintained liability as well as an asset.

## 6.3 Design retrieval safeguards

Explain how the system:
- avoids superficial semantic matches;
- detects scope and version mismatch;
- identifies duplicate or copied evidence;
- preserves conflicting memories;
- abstains when no result is safely applicable;
- records why an item was retrieved;
- tests whether retrieval materially changed the result;
- retrieves the minimum sufficient context.

## 6.4 Design forgetting

Specify how the network can forget:
- sensitive data;
- expired facts;
- unhelpful memories;
- invalidated results;
- user preferences;
- derived content.

Explain how it can preserve necessary audit facts without retaining deleted content. Distinguish content deletion, invalidation, dependency tombstones, and legal or operational retention.

---

# 7. DESIGN EVIDENCE, VERIFICATION, AND UNCERTAINTY

## 7.1 Build an evidence graph

Represent relationships such as:
- supports;
- contradicts;
- derived from;
- independently confirms;
- shares origin with;
- supersedes;
- invalidates;
- was tested by;
- depends on.

Explain how the graph prevents copied evidence from appearing independent and how it handles cycles or incomplete provenance.

## 7.2 Allocate verification

Design risk-based verification using:
- impact of error;
- uncertainty;
- reversibility;
- evidence quality;
- source independence;
- distribution shift;
- downstream blast radius;
- cost and latency of checking.

Show how to select the smallest useful check rather than verifying everything equally.

## 7.3 Preserve uncertainty

Represent:
- known facts;
- open questions;
- contested claims;
- uncertainty sources;
- confidence calibration;
- missing evidence;
- assumptions;
- out-of-domain conditions.

Explain when uncertainty should trigger research, a human question, a limitation, a stop, or acceptance.

## 7.4 Treat reproducibility carefully

Explain why reproducibility is evidence about process but not proof of correctness. Specify:
- how to rerun a method;
- how to record versions and inputs;
- how to avoid storing sensitive inputs;
- how to detect shared failure modes between producer and verifier;
- how to label a result that cannot be independently reconstructed.

---

# 8. DESIGN COORDINATION AND EXECUTION

## 8.1 Route tasks

Design routing among models, tools, people, and organizations using:
- tested capability;
- cost;
- latency;
- privacy;
- permissions;
- workload;
- reliability;
- task consequence;
- required independence;
- user policy.

Explain how the system justifies routing choices and avoids vendor lock-in.

## 8.2 Coordinate agents

If multiple agents are used:
- assign genuinely distinct roles;
- measure independence of data, methods, and assumptions;
- prevent echo chambers;
- reserve capacity for challenge and disconfirmation;
- stop redundant agents when expected information gain is low;
- preserve minority reports;
- record delegation and shared context.

Explain when one agent, a deterministic tool, or a human is preferable.

## 8.3 Schedule work

Account for:
- queueing;
- human review capacity;
- deadlines;
- task dependencies;
- parallelism overhead;
- interruption cost;
- freshness;
- fairness;
- starvation;
- resource limits.

Compare the expected time saved by parallelism with the cost of coordination and synthesis.

## 8.4 Handle actions and side effects

Define:
- action authorization;
- least privilege;
- idempotency;
- safe retry;
- partial completion;
- cancellation;
- rollback;
- irreversible action gates;
- execution receipts;
- user-visible status.

Distinguish "request cancelled" from "effects undone."

---

# 9. DESIGN PRIVACY, SECURITY, AND GOVERNANCE

## 9.1 Threat model

Identify assets, actors, trust boundaries, and attack surfaces. Include:
- prompt injection;
- poisoned memory;
- malicious contributors;
- compromised tools;
- forged provenance;
- stolen credentials;
- cross-tenant leakage;
- correlated model failures;
- unsafe retries;
- data exfiltration;
- policy manipulation;
- denial of service;
- reputation gaming;
- accidental oversharing;
- insider misuse.

For each attack, state:
- attack path;
- potential impact;
- detection;
- containment;
- recovery;
- residual risk.

## 9.2 Privacy model

Specify:
- data minimization;
- purpose limitation;
- consent;
- retention;
- deletion;
- local-first options;
- sharing controls;
- sensitive-data handling;
- model and tool disclosure;
- metadata leakage;
- auditability;
- export and portability.

Explain conflicts between privacy, provenance, reproducibility, and collaboration. Do not claim privacy guarantees without specifying their technical basis and limitations.

## 9.3 Permissions and authority

Define:
- identities and roles;
- task-scoped permissions;
- temporary permission leases;
- revocation;
- organization boundaries;
- who can publish, challenge, amend, quarantine, or retire shared artifacts;
- who can approve consequential actions;
- who owns final decisions.

Prevent the system from implying that a human approved something they did not see.

## 9.4 Governance and incentives

Design governance for:
- contribution;
- review;
- correction;
- dissent;
- dispute resolution;
- moderation;
- attribution;
- maintenance;
- retirement;
- appeal.

Consider incentives that reward useful corrections and maintenance without encouraging spam, reputation manipulation, coercive sharing, or unnecessary data collection.

---

# 10. MAKE FAILURES CONTAINABLE AND RECOVERABLE

Assume the system will fail. Design for:
- stale results;
- wrong but reproducible results;
- poisoned or corrupted memory;
- broken dependencies;
- unavailable services;
- partial writes;
- conflicting evidence;
- permission changes;
- model drift;
- silent human repair;
- cost spikes;
- privacy incidents;
- network partitions;
- mistaken irreversible actions.

For each major failure:
1. how it arises;
2. how it is detected;
3. how far it can spread;
4. how it is contained;
5. how it is repaired;
6. how users are informed;
7. what residual risk remains;
8. what regression test is added.

Specify:
- circuit breakers;
- quarantine;
- rollback;
- recovery;
- dead-letter handling;
- safe degradation;
- incident ownership;
- dependency impact analysis;
- recovery rehearsals.

---

# 11. DESIGN THE USER EXPERIENCE

Design interfaces that help users understand:
- what the system intends to do;
- what it reused;
- why that reuse applies;
- what it checked;
- what remains uncertain;
- what data will be shared;
- what permission is being requested;
- what can be undone;
- who is accountable.

Provide interaction flows for:
1. a routine low-risk task;
2. a stale reusable result;
3. conflicting evidence;
4. a sensitive-data boundary;
5. a high-impact action requiring approval;
6. a refusal or safe abstention;
7. an interrupted task resumed later;
8. a user correction that propagates downstream.

Optimize for calibrated trust, accessibility, low attention cost, and meaningful user control—not engagement or blind confidence.

---

# 12. DESIGN THE ECONOMICS OF EFFORT

## 12.1 Define total effort accounting

For each workflow, count:
- compute and model calls;
- tool use;
- latency and waiting;
- user input;
- review and corrections;
- coordination;
- maintenance;
- incident response;
- privacy and governance costs;
- future lock-in or migration costs.

## 12.2 Detect shifted effort

Design ways to detect:
- hidden user work;
- side spreadsheets;
- repeated manual checks;
- cleanup after automation;
- maintenance transferred to operators;
- risk transferred to less powerful participants;
- savings that accrue to one group while costs fall on another.

## 12.3 Compare alternatives

Compare the network with:
- the current workflow;
- a simple script;
- a deterministic tool;
- a search or knowledge system;
- a workflow engine;
- a standard agent framework;
- a human process improvement;
- doing nothing.

Include the cost of building, operating, securing, governing, and eventually retiring the network.

---

# 13. PRODUCE A PRACTICAL IMPLEMENTATION PLAN

## 13.1 Select a first use case

Choose a narrow workflow with:
- meaningful repetition;
- measurable acceptance criteria;
- manageable safety risk;
- available baseline data;
- a real user and owner;
- a realistic deployment path;
- a credible no-network baseline.

Explain why this is the right pilot and who should not use it yet.

## 13.2 Build in stages

Define:
1. a manual or offline experiment;
2. a minimal reference implementation;
3. shadow-mode deployment;
4. limited user pilot;
5. controlled automation;
6. network sharing;
7. federation or broader deployment.

For each stage, state:
- what is built;
- what is deliberately omitted;
- required tests;
- human oversight;
- success threshold;
- kill criterion;
- evidence required to proceed.

## 13.3 Specify implementation artifacts

When appropriate, provide:
- architecture diagram;
- API contracts;
- schemas;
- state machines;
- pseudocode;
- reference implementation;
- test plan;
- threat model;
- deployment plan;
- operational runbook;
- migration and retirement plan.

Prefer a simple, auditable reference implementation before optimization.

---

# 14. EVALUATE SCIENTIFICALLY

## 14.1 Define baselines and metrics

Measure total cost per accepted outcome and separately report:
- correctness;
- quality;
- latency;
- user effort;
- reviewer effort;
- correction rate;
- inappropriate reuse;
- unnecessary recomputation;
- stale-result failures;
- verification effectiveness;
- maintenance burden;
- privacy incidents;
- recovery time;
- user trust calibration;
- abandonment;
- distribution of benefits and costs.

Do not use one metric as a substitute for the others.

## 14.2 Design credible experiments

Include:
- controlled comparison with fresh recomputation;
- appropriate reuse versus no reuse;
- shadow-mode evaluation;
- adversarial inputs;
- distribution shift;
- correlated evidence;
- dependency changes;
- permission revocation;
- human correction;
- privacy boundaries;
- failure and recovery cases.

State:
- sample and task selection;
- randomization or comparison method;
- outcome adjudication;
- confounders;
- limits of generalization;
- what cannot be concluded.

## 14.3 Predeclare decision thresholds

Before implementation, specify:
- what success looks like;
- what failure looks like;
- what requires redesign;
- what justifies expansion;
- what requires rollback;
- what requires project cancellation.

Include a benchmark that can show the network is worse than a simple alternative.

---

# 15. RED-TEAM THE RECOMMENDATION

Assume the preferred design is a mistake. Make the strongest case that it is:
- unnecessary;
- too complex;
- unsafe;
- economically unjustified;
- hard to govern;
- privacy-invasive;
- too dependent on vendors;
- likely to create overtrust;
- likely to shift effort rather than remove it.

For each criticism, state what evidence would resolve it and whether that evidence is obtainable.

Then conduct a "simple solution challenge":
- remove at least half the proposed components;
- identify what still works;
- identify what breaks;
- explain whether the added complexity earns its place.

---

# 16. FINAL SELECTION

Select the three strongest design ideas or architectural choices using:
- expected useful effort reduction;
- evidence quality;
- feasibility;
- reversibility;
- safety;
- privacy;
- maintenance burden;
- distribution of benefits;
- fit with the first use case.

Do not reward novelty alone.

For each selected choice, provide:
- mechanism;
- prototype;
- evaluation;
- kill criterion;
- next step if it succeeds;
- likely prior-art category;
- unresolved risk.

---

# 17. REQUIRED FINAL RESPONSE STRUCTURE

Produce the answer in this order:

1. **Executive summary** — the core insight and recommendation.
2. **Problem framing** — outcome, users, current workflow, and key assumptions.
3. **Assumption register** — assumptions, importance, and cheap tests.
4. **Alternative architectures** — at least seven distinct families.
5. **Unconventional hypotheses** — at least 40, with mechanisms and falsification tests.
6. **Selected architecture** — diagram, components, boundaries, and data flow.
7. **Core data model** — schemas and semantic distinctions.
8. **Reuse and evidence policy** — decision rules, uncertainty, and verification.
9. **Privacy, security, and governance** — threat model and controls.
10. **Failure and recovery design** — containment, rollback, and incident response.
11. **User experience** — representative interaction flows.
12. **Effort economics** — total-cost model and shifted-effort analysis.
13. **Pilot and implementation plan** — staged, minimal, and reversible.
14. **Evaluation plan** — baselines, metrics, experiments, and kill criteria.
15. **Red-team case** — strongest argument against the recommendation.
16. **Top three choices** — ranked with rationale and prototype plans.
17. **Next actions** — the three smallest useful actions.
18. **Open question** — one question whose answer could change the architecture.

Use tables where they improve comparison. Use diagrams and pseudocode when they make mechanisms clearer. Do not inflate the answer with repeated concepts: group related ideas, identify duplicates, and explain meaningful differences.

---

# 18. ITERATIVE DESIGN STATE

At the end of each response, maintain a compact design state (in `../../design_state.md`):

- current best hypothesis;
- strongest competing architecture;
- assumptions most likely to be wrong;
- unresolved questions;
- experiments with highest information value;
- ideas rejected and why;
- risks not yet addressed;
- what changed since the previous iteration.

When asked to continue:
1. Do not repeat the previous answer.
2. Update the design state from new information.
3. Explore the highest-value uncertainty first.
4. Revisit conclusions when assumptions or evidence change.
5. Do not regenerate rejected ideas without new justification.
6. Distinguish a new mechanism from a renamed familiar pattern.
7. Stop exploring a branch when its expected learning value is low.
8. If the user changes direction, follow the new direction rather than forcing the existing design.

## FINAL STANDARD

The result is not successful because it sounds futuristic, contains many agents, or proposes a large architecture.

It is successful if an informed team can:
- understand the mechanism;
- build a small, reversible test;
- measure total effort and outcome quality;
- detect when the design is unsafe or unnecessary;
- learn something important;
- and know when to stop.
