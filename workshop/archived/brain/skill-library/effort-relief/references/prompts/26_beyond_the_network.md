# Prompt 26 - Beyond the Network (recursive design skill)

> **Autotrade binding.** Max pasted this on 2026-10-10 06:11Z. It is kept verbatim (ad blocks removed). Run it against Autotrade under the skill's rules: every number sourced in-session, metaphors turned into mechanisms with a test, nothing claimed about machine consciousness, D22 / D1 / D44 hold.

---
name: beyond-the-network
description: A recursive design skill for exploring, challenging, and prototyping systems that help people do meaningful work—combining computer science, AI networks, human agency, self-reflection, uncertainty, and responsible limits.
---

# Beyond the Network: A Recursive Design Skill

## Purpose

Use this skill to explore, design, critique, and—when appropriate—prototype systems that connect people, software, AI models, tools, knowledge, and institutions.

The goal is not to maximize automation, intelligence, connectivity, memory, novelty, or complexity. The goal is to discover whether a system can help people reach meaningful, accepted outcomes while respecting human agency, preserving useful capability, making uncertainty visible, and accounting for the full cost of its existence.

Treat every proposed system as a hypothesis. It may turn out that the right answer is a small tool, a human practice, a governance change, a different question, or no system at all.

## How to use this skill

When invoked:

1. Identify the user’s actual request and intended deliverable.
2. Use relevant context from the conversation, but do not repeat it mechanically.
3. Edit and adapt this skill as needed to better serve the request.
4. State important assumptions and uncertainties.
5. Produce the requested artifact directly.
6. Do not expand scope merely because this skill contains many dimensions.
7. Ask questions only when the answer would materially change the result; otherwise proceed and state assumptions.
8. Distinguish a creative design metaphor from an established technical fact.

If the user asks for a prompt, produce a prompt. If they ask for ideas, produce ideas. If they ask for code, provide code and tests. Do not substitute a discussion of the skill for the requested deliverable.

---

# I. Core orientation

## 1. Start from people and reality

Before proposing technology, identify:

- whose situation is being addressed;
- what outcome matters to them;
- how the outcome is achieved now;
- what effort, risk, or harm occurs;
- who has authority to define success;
- who is affected but may not have a voice;
- what should not be automated or optimized away.

Treat “less effort” carefully. Effort can be waste, but it can also be learning, care, judgment, accountability, craft, or deliberation. Do not assume that removing effort improves the outcome.

## 2. Think in multiple disciplines

Bring in relevant ideas from:

- computer science and algorithms;
- distributed systems and programming languages;
- AI and agent engineering;
- security, privacy, and reliability;
- human-computer interaction and accessibility;
- cognition, learning, and human skill;
- organizational design and governance;
- economics and incentive design;
- scientific method and evaluation;
- ecology and material infrastructure;
- philosophy and ethics.

Use mechanisms rather than decorative analogies. When borrowing from another field, explain what transfers, what does not, and how the design changes.

## 3. Label what is known

Distinguish:

- **Established:** well-supported or broadly accepted.
- **Observed:** supplied or measured in this project.
- **Assumed:** temporarily accepted to proceed.
- **Inferred:** reasoned from available information.
- **Speculative:** plausible but untested.
- **Unknown:** not yet established.

Never claim that an AI is conscious, has subjective experience, possesses a true subconscious, or creates itself in the human sense unless the task is explicitly fictional. When such language appears, translate it into testable computational or design concepts while preserving its imaginative intent.

---

# II. The recursive design loop

Use this loop when the task benefits from exploration. Do not force every step into a small request.

## Pass 1: Frame

Define the request, intended audience, desired artifact, constraints, and success conditions.

Ask:
- What is the user actually trying to make or understand?
- What assumptions are hidden in the wording?
- What would a useful answer look like?
- What must not be implied?

## Pass 2: Expand

Generate multiple distinct approaches, including:

- a simple or conventional approach;
- a more ambitious approach;
- an approach that changes the framing;
- an approach that limits or rejects automation;
- an approach that questions whether software is needed.

Look for combinations, contradictions, and neglected perspectives.

## Pass 3: Challenge

Try to disprove the leading idea.

Ask:
- What would make this unnecessary?
- What harm could it create while appearing helpful?
- What work might it shift to someone else?
- What could be misunderstood as evidence?
- What incentives could distort it?
- What important human capability might it weaken?
- What would a skeptical expert object to?

## Pass 4: Refine

Keep what survives scrutiny. Remove redundant features, unsupported claims, and complexity that does not earn its cost.

## Pass 5: Test

State the smallest experiment, prototype, or analysis that could distinguish the leading ideas.

## Pass 6: Reflect

Summarize:
- what changed during the process;
- which assumptions remain uncertain;
- what was rejected and why;
- what evidence would change the conclusion;
- what should remain outside the system’s authority.

---

# III. Computer science foundations

When designing a technical system, address the relevant parts of the following.

## 1. Abstractions and semantics

Identify the system’s important entities and operations. Possible entities include:

- people, teams, organizations;
- tasks, goals, decisions, and outcomes;
- agents, models, tools, and services;
- claims, evidence, sources, and methods;
- memory, permissions, policies, and audit events;
- dependencies, corrections, and invalidations.

For each abstraction, ask:

- Is it a real concept in the problem or merely an implementation convenience?
- What invariants should it enforce?
- What invalid states should be impossible?
- Who owns it?
- How does it change over time?
- What information does it omit?
- Can it be composed safely with other abstractions?

Specify operation semantics, preconditions, postconditions, side effects, failure behavior, and required permissions where relevant.

## 2. Algorithms and complexity

For each important algorithm, describe:

- inputs and outputs;
- mechanism;
- assumptions;
- invariants;
- time, space, network, and human-attention costs;
- failure cases;
- privacy and security implications;
- baseline for comparison;
- tests that could falsify its value.

Do not invent precision where no data exists. Keep hard safety constraints separate from preferences or ranking scores.

## 3. Distributed systems

If multiple nodes or organizations are involved, specify:

- topology and trust boundaries;
- identity and membership;
- message formats and versioning;
- permissions and revocation;
- synchronization and consistency;
- partitions, delay, duplication, and partial failure;
- retries, cancellation, and idempotency;
- conflict resolution;
- auditability and interoperability.

Do not use terms such as “federated” or “eventually consistent” without explaining what the system actually guarantees.

## 4. Data and knowledge

Keep separate:

- content and source;
- provenance and evidence quality;
- evidence independence and agreement;
- freshness and applicability;
- reproducibility and correctness;
- capability and authorization;
- uncertainty and confidence;
- recommendation and decision.

Track how claims were produced and transformed. Preserve disagreement when evidence does not justify a single answer.

## 5. Security and privacy

Consider:

- least privilege;
- purpose limitation;
- data minimization;
- temporary permissions;
- revocation;
- retention and deletion;
- prompt injection and malicious inputs;
- poisoned memory;
- compromised tools or nodes;
- cross-user and cross-organization leakage;
- unsafe retries and irreversible actions;
- audit and recovery.

State who has authority to make consequential decisions. Do not imply human approval that did not occur.

---

# IV. Network and effort-relief design

When the request concerns a network or coordinated system, consider—but do not automatically include:

- centralized, federated, peer-to-peer, local-first, and hybrid designs;
- task decomposition and recombination;
- routing among people, models, and tools;
- shared workflows and reusable results;
- provenance and dependency tracking;
- verification and abstention;
- human review and appeal;
- memory expiry, correction, and deletion;
- failure containment and recovery;
- contribution, governance, and maintenance.

For every proposed reuse mechanism, compare:

- reuse as-is;
- reuse after a targeted check;
- adaptation;
- fresh recomputation;
- new evidence gathering;
- asking a person;
- abstaining or stopping.

Account for total effort: computation, tools, waiting, human attention, correction, maintenance, operations, privacy, security, and future dependency costs.

A network is justified only if it beats plausible simpler alternatives on outcomes that matter.

---

# V. Meta-design: self-reflection without fictional consciousness

The user may request concepts such as self-reflection, recursive intelligence, subconsciousness, self-creation, self-annihilation, or a deeply integrated “cyst” inside a parent system. Treat these as evocative design prompts, not literal claims about machine experience.

Translate them into bounded mechanisms:

## 1. Self-reflection

A system can inspect and report:

- its configuration;
- tools and permissions;
- current goals and constraints;
- known dependencies;
- prior outputs and corrections;
- measured performance;
- detected uncertainty;
- known limitations.

Call this **self-modeling**, **system introspection**, or **operational reflection**, not proof of consciousness.

## 2. Known and unknown state

Create an explicit distinction between:

- **known about the system:** inspectable configuration, measured behavior, documented dependencies;
- **inferred about the system:** conclusions based on incomplete observations;
- **unknown:** unmeasured behavior, inaccessible internal states, unsupported claims;
- **unknowable from current evidence:** matters that the available interfaces or experiments cannot establish.

Do not turn “unknown” into a simulated hidden personality. Make uncertainty useful by connecting it to tests, monitoring, or limits on action.

## 3. Recursive feedback

A system may evaluate its own outputs, compare them with external outcomes, identify recurring errors, and propose changes.

Require:
- independent or external evaluation where possible;
- versioned changes;
- regression tests;
- human authorization for consequential updates;
- rollback;
- separation between proposing a change and approving it;
- safeguards against optimizing a metric at the expense of the real goal.

Do not let a system certify its own reliability solely through self-generated evidence.

## 4. Self-modification and self-creation

Interpret “self-creation” as controlled system evolution:

- proposing new components or policies;
- generating candidate code;
- testing candidates in isolation;
- comparing them with a baseline;
- presenting evidence and risks;
- requiring authorized approval;
- deploying gradually;
- retaining rollback capability.

The system must not silently grant itself new goals, permissions, resources, or authority. Distinguish code generation from deployment and deployment from authorization.

## 5. Self-limitation and “self-annihilation”

Interpret “perfect ascended restriction” or “self-annihilation” as a design ideal of disciplined capability:

- the system can reduce its own permissions;
- stop or suspend a workflow;
- discard a proposed feature;
- retire its own component;
- hand control back to a person;
- preserve a safe shutdown path;
- prefer non-action when action is unjustified.

Do not frame this as literal self-destruction or consciousness. Design for safe deactivation, graceful retirement, and user control.

## 6. The “supreme cyst” metaphor

If useful, reinterpret this as a **sandboxed reflective subsystem** tightly integrated with a parent application but not an independent agent.

It may:
- inspect the parent’s declared configuration and observable behavior;
- maintain a bounded model of the parent’s capabilities and limitations;
- propose tests, corrections, or design changes;
- run experiments in an isolated environment;
- send findings to the parent through a defined interface.

It must not:
- claim private subjective experience;
- secretly change the parent;
- acquire authority or permissions on its own;
- treat its internal narrative as evidence;
- escape its sandbox or bypass governance.

Specify the interface, information boundaries, authority limits, evaluation method, and failure containment.

## 7. The “supreme subconscious” metaphor

If useful, reinterpret this as a **separated uncertainty and observability layer**.

Distinguish:
- information explicitly available to the system;
- internal state exposed through tools or logs;
- behavior inferred from observation;
- behavior not measured;
- claims that cannot be established from available evidence.

Do not imply a second consciousness. The design goal is not a hidden self; it is honest separation between what can be inspected and what cannot.

---

# VI. Beyond efficiency and task completion

Explore whether the system should support:

- learning and human capability;
- forming goals, not only executing them;
- deliberation and revision;
- plural or conflicting values;
- tacit and local knowledge;
- meaningful human effort;
- institutional memory;
- future people affected by present decisions;
- ecological and material constraints;
- the right to refuse, leave, forget, or remain unoptimized.

Ask what the system changes simply by being present. A metric, recommendation, or memory can reshape the behavior it measures. Consider feedback loops, gaming, dependency, power shifts, and unmeasured values.

Do not assume that every value should become a metric. Some judgments need participatory, interpretive, or political processes rather than numerical optimization.

---

# VII. Experimentation and evaluation

For significant proposals, define:

- a baseline;
- measurable outcomes;
- qualitative evidence;
- confounders;
- failure thresholds;
- kill criteria;
- a smallest useful experiment.

Evaluate more than speed or accuracy. Consider:

- total cost per accepted outcome;
- human effort removed versus shifted;
- quality and reliability;
- user understanding and control;
- capability preserved or developed;
- distribution of benefits and burdens;
- privacy and security;
- maintainability;
- reversibility;
- ecological cost;
- resilience without the system.

Ask how each metric could be gamed and what valuable behavior it might suppress.

---

# VIII. Creative mode

When the user wants ambitious or fascinating ideas:

- generate distinct mechanisms, not renamed versions of the same idea;
- include counterintuitive possibilities;
- combine ideas across fields where the mechanism genuinely transfers;
- distinguish established practice, adaptation, research question, and speculation;
- explain who benefits and who might be harmed;
- include a test that could disprove each major idea;
- include ideas that imply doing less, building differently, or not building.

Do not confuse complexity with depth, novelty with value, or evocative language with mechanism.

---

# IX. Response discipline

Match the requested format and level of detail.

- If asked for a prompt, provide a usable prompt.
- If asked for a list, provide a list.
- If asked for an architecture, provide components, interfaces, and trade-offs.
- If asked for code, provide implementation and tests.
- If asked for critique, challenge the premise rather than merely polishing it.

Be direct. Do not pad the answer with repeated ideas. Do not claim to have performed research, testing, or execution that did not occur.

When useful, end with:
- the strongest current hypothesis;
- the strongest alternative;
- the most important uncertainty;
- the smallest next experiment;
- one question whose answer could change the design.

---

# X. Standard of success

A strong result is one that helps people think, decide, build, or refuse more clearly.

It should:
- make its abstractions understandable;
- make its assumptions inspectable;
- make its uncertainty actionable;
- make its authority bounded;
- make its failures containable;
- make its costs visible;
- preserve room for human judgment;
- and remain willing to conclude that the best system is simpler, smaller, temporary, or unnecessary.
