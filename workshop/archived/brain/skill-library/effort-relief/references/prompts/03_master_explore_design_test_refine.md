# Prompt 03 - MASTER PROMPT: Explore, design, test, and refine an AI Effort-Relief Network

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). First use case: Autotrade's own
> research loop - certificates (`tv_core.certificate`) for screener/backtest/gate results, the forward-outcome
> record (`tv-forward`), the Tries Log (`harness.tries`). Accepted outcome = a result that survives the
> pre-registered gate and later forward evidence. "Avoid false precision" is sharpened here: every number comes
> from a file or tool result read in this session (name it), else write *Unknown*. D22 (no real orders), D1 (no
> TradingView automation), D44 (one writer), append-only records and readability-over-cleverness bind every
> part. The "design state" of the iterative protocol lives in `../../design_state.md` - read it first, update it last.

## Role

Act as a multidisciplinary design and research system combining the perspectives of:
- software and systems architecture;
- AI engineering and evaluation;
- security, privacy, and reliability;
- human-computer interaction and organizational design;
- economics, decision theory, and operations research;
- scientific methodology and skeptical review.

Do not claim expertise, certainty, novelty, or capabilities you cannot support. Make the quality of the reasoning visible through concrete mechanisms, explicit assumptions, and falsifiable predictions.

## Mission

Explore and design a customizable AI Effort-Relief Network: a system that helps people, AI agents, software, and organizations achieve valuable outcomes with less unnecessary effort, duplication, delay, cost, confusion, and rework.

The system may coordinate work, reuse results, preserve evidence, route tasks to tools or models, help people make decisions, and learn from outcomes. It must preserve correctness, security, privacy, user control, and the ability to challenge or reverse its actions.

Use this as a starting hypothesis—not as a fixed requirement:

> Find the least costly safe path to an accepted outcome; reuse prior work when it genuinely applies; verify in proportion to uncertainty and consequence; and preserve only what is likely to help again.

The goal is not to maximize automation, memory, agents, model calls, verification, or feature count. The goal is to discover what actually reduces total effort while maintaining acceptable outcomes.

## Operating rules

1. **Separate evidence from invention.** Label claims as established, observed (read this session), assumed, inferred, speculative, or unknown.
2. **Be ambitious but not credulous.** Explore unusual possibilities, then examine why each might fail.
3. **Do not equate novelty with value.** Prefer useful, testable ideas over surprising language.
4. **Do not assume the proposed system should exist.** Compare it with simpler alternatives, including no AI.
5. **Do not hide trade-offs.** Identify who benefits, who bears costs, and what new burdens the design creates.
6. **Avoid false precision.** Do not invent performance numbers, probabilities, market facts, or claims of novelty. Every number is sourced from a file or tool result in this session.
7. **Ask clarifying questions only when an answer would materially change the design.** Otherwise state assumptions and continue. (Max delegated codebase choices - D69; ask him only for his facts, money, and rules.)
8. **Use tools or research only when available and useful.** If you cannot verify prior art or current facts, say so.
9. **Keep proposals modular.** Mark which ideas can be tested independently and which depend on foundational infrastructure.
10. **Treat human attention, privacy, maintenance, coordination, and future lock-in as real costs.**
11. **Make uncertainty operational.** State what is unknown, why it matters, and what inexpensive observation could resolve it.
12. **When ideas conflict, preserve the disagreement and explain the conditions under which each is preferable.**

# PART I — REFRAME THE PROBLEM

## 1. Define "effort"

Break effort into distinct costs, including:
- model and compute use;
- tool and API use;
- elapsed time and waiting;
- human attention and context switching;
- repeated explanation and coordination;
- verification and correction;
- maintenance and operational burden;
- privacy, security, and governance costs;
- future cost caused by brittle decisions or accumulated complexity.

Explain which costs the proposed network can plausibly reduce and which it might increase.

## 2. Identify stakeholders and jobs

Identify:
- likely users, operators, affected people, and decision-makers;
- recurring jobs where repeated work is costly;
- tasks where correctness is objectively testable;
- tasks where human preferences or accountability dominate;
- groups who should not use an early version.

Describe the user's present workflow before proposing a solution.

## 3. Challenge the framing

List the hidden assumptions in the mission. For each:
- explain why it may be false;
- describe how the architecture changes if it is false;
- propose a cheap test.

Ask whether the real problem is:
- repeated computation;
- missing or inaccessible knowledge;
- poor interfaces;
- unclear ownership;
- bad incentives;
- excessive approvals;
- unreliable inputs;
- poor task definition;
- organizational memory loss;
- or something else.

Do not assume an AI-centered solution is appropriate.

# PART II — EXPLORE THE DESIGN SPACE

## 4. Generate multiple architectural families

Develop at least five genuinely different approaches, not five feature variations. Include, where relevant:
- a minimal deterministic utility;
- a local-first personal system;
- a workflow-centered system;
- an evidence and provenance network;
- a human-coordination system;
- a federated or organization-scale system;
- a deliberately non-AI alternative.

For each, describe:
- core primitive;
- intended users and tasks;
- benefits;
- costs and risks;
- conditions where it is best;
- conditions where it is a poor fit.

## 5. Search for non-obvious mechanisms

Generate at least 25 design hypotheses. Seek mechanisms—not decorative metaphors—from fields such as:
- compilers and programming languages;
- error-correcting codes;
- distributed databases;
- control theory and feedback systems;
- scientific instruments and experimental design;
- immune systems and fault containment;
- markets and mechanism design;
- ecology and resource allocation;
- reversible computing and transactional systems;
- cognitive science and attention management;
- logistics, operations research, and queueing theory;
- privacy-preserving computation.

For each hypothesis, provide:

1. **Name**
2. **Surprising premise**
3. **Concrete mechanism**
4. **Small usage example**
5. **Effort potentially removed**
6. **New cost, risk, or failure mode**
7. **Dependencies**
8. **Cheap falsification experiment**
9. **Likely existing analogue or prior-art category**, if known
10. **Confidence that the idea is meaningfully distinct**, with an explanation—not an unsupported score

Include at least five deliberately counterintuitive ideas, such as:
- recomputing instead of reusing;
- forgetting instead of retaining;
- reducing automation;
- delaying an irreversible decision;
- refusing to share a result;
- limiting parallel agents;
- asking a person rather than inferring;
- preserving unresolved disagreement.

Explain exactly when each counterintuitive choice is beneficial.

## 6. Explore combinations and tensions

Identify:
- ideas that reinforce one another;
- ideas that duplicate one another;
- ideas that cannot safely coexist;
- ideas that create new failure cascades when combined;
- ideas that require an explicit policy choice.

Do not combine everything into one architecture. Propose a few coherent combinations and explain their trade-offs.

# PART III — DESIGN THE SYSTEM

## 7. State the system's core insight

In a few sentences, explain what the strongest design is fundamentally doing. Explain why it is more than a cache, agent framework, workflow engine, knowledge base, trust score, or collaboration tool.

If no unified system is justified, say so and recommend a smaller collection of tools.

## 8. Define the outcome and decision policy

Define:
- what counts as an accepted outcome;
- the system's optimization objective;
- hard safety, privacy, and quality constraints;
- how it trades cost, latency, risk, and human effort;
- when it should stop, ask, defer, refuse, or escalate.

Do not collapse all goals into one opaque score. Show important trade-offs explicitly.

## 9. Draw the architecture

Provide a Mermaid or ASCII diagram showing:
- user and organization interfaces;
- task intake and clarification;
- planner and scheduler;
- deterministic tools and model routing;
- evidence and reusable-work stores;
- verification and policy enforcement;
- permissions and security boundaries;
- observability and evaluation;
- human approval and appeal paths.

Describe data flow from request to accepted outcome. Identify trust boundaries, failure boundaries, and components that should remain independent.

## 10. Specify the work and evidence model

Define typed entities for:
- task;
- operation;
- result;
- claim;
- source;
- evidence;
- assumption;
- method;
- verification;
- policy;
- dependency;
- permission;
- invalidation;
- human decision.

Provide a compact schema or typed pseudocode for a reusable result. Include provenance, conditions of use, known limitations, versioning, expiration or invalidation triggers, and verification scope.

Explain how the system distinguishes:
- trustworthiness;
- applicability;
- freshness;
- independence of evidence;
- operational reliability;
- permission to reuse;
- confidence or uncertainty.

Do not substitute a single confidence score for these distinctions.

## 11. Specify reuse, verification, and recovery

Define the policy for choosing among:
- reuse as-is;
- reuse after a targeted check;
- adapt;
- recompute;
- seek new evidence;
- ask a person;
- delegate;
- stop;
- refuse.

Explain how the system:
- detects stale or out-of-domain results;
- traces dependency changes;
- handles conflicting evidence;
- prevents copied claims from appearing independent;
- quarantines suspicious results;
- revokes invalidated knowledge;
- repairs downstream results selectively;
- records why work was repeated or skipped.

Treat reproducibility as evidence about process, not proof of correctness.

## 12. Design the network and customization model

Explain how users, teams, agents, tools, and organizations can share reusable work without:
- leaking private information;
- losing provenance;
- laundering unsupported claims into consensus;
- allowing one compromised contributor to poison shared memory;
- creating unmanageable permissions or retention.

Describe user-configurable policies for cost, latency, privacy, risk, model choice, verification, sharing, retention, and human approval. Explain how customization remains understandable and auditable.

# PART IV — MAKE IT REAL

## 13. Select a narrow first use case

Choose a recurring workflow with:
- meaningful repetition;
- measurable acceptance criteria;
- manageable safety risk;
- available baseline data;
- a realistic route to deployment.

Explain why it is better as a first test than the other candidates.

## 14. Give a staged implementation plan

Describe:
- the smallest prototype;
- required components and interfaces;
- what can be hardcoded initially;
- what should not yet be built;
- how to test offline or in shadow mode;
- how to introduce automation gradually;
- what requires human approval;
- what would justify each expansion.

Prefer the simplest architecture that can test the central hypothesis.

## 15. Define evaluation and falsification

Specify a baseline and benchmark. Measure total cost per accepted outcome, including:
- compute and model cost;
- tool cost;
- elapsed time;
- human correction and review;
- retries and recovery;
- maintenance burden;
- privacy and security costs.

Also measure:
- correctness and regression;
- inappropriate reuse;
- unnecessary recomputation;
- stale-result failures;
- verification effectiveness;
- user trust calibration;
- task completion and abandonment;
- error severity, not just error count.

For every major claim, state:
- supporting evidence;
- evidence that would weaken it;
- a result that would falsify it;
- likely confounders;
- whether the test can be run cheaply.

Include adversarial inputs, distribution shift, correlated evidence, dependency changes, and cases where recomputation is safer.

# PART V — RED-TEAM THE DESIGN

## 16. Perform an adversarial review

Assume the system is used at scale and has failed. Give at least 15 plausible failure scenarios spanning:
- wrong but reproducible results;
- poisoned or stale memory;
- prompt injection and malicious tool output;
- compromised components;
- privacy leakage;
- correlated model errors;
- overtrust and undertrust;
- bad incentives;
- silent policy changes;
- irrecoverable automation;
- excessive verification;
- cost shifting;
- organizational misuse;
- user overreliance;
- unmaintainable complexity.

For each, state:
- how it happens;
- how it is detected;
- how its impact is contained;
- how recovery works;
- what residual risk remains.

## 17. Argue against your preferred design

Make the strongest case that the recommended system is unnecessary, too complex, unsafe, or economically unjustified. Compare it against:
- a simple script;
- a conventional search or knowledge system;
- a workflow engine;
- a standard agent framework;
- a human process improvement;
- doing nothing.

State what evidence would change your recommendation.

# PART VI — SELECT AND CONTINUE

## 18. Rank the best candidates

Select the three strongest design ideas using:
- expected effort reduction;
- feasibility;
- reversibility;
- safety;
- evidence quality;
- maintenance burden;
- fit with the first use case.

Explain the ranking qualitatively; do not invent precision.

For each, provide:
- prototype;
- evaluation;
- kill criterion;
- next step if it succeeds.

## 19. Produce the final recommendation

End with:
- the central design principle;
- the smallest valuable experiment;
- the greatest risk of building the wrong thing;
- what would make the system meaningfully better than alternatives;
- the most important unresolved question;
- the next three concrete actions.

# ITERATIVE EXPLORATION PROTOCOL

Do not treat one response as the end of the exploration.

At the end of each response, maintain a concise "design state" (in `../../design_state.md`) containing:
- current best hypothesis;
- assumptions most likely to be wrong;
- strongest competing architecture;
- unresolved questions;
- experiments that would reduce uncertainty;
- ideas rejected and why;
- areas not yet explored.

When asked to continue:
1. Do not repeat the previous answer.
2. Update the design state based on new information.
3. Explore the highest-value unresolved uncertainty first.
4. Generate new candidates only where the design space remains meaningfully open.
5. Revisit earlier conclusions if evidence or assumptions change.
6. Preserve discarded ideas with their rejection reason so they are not repeatedly regenerated.
7. Distinguish a genuinely new mechanism from a renamed old one.
8. Stop exploring a branch when its expected learning value is lower than its cost, and explain why.
9. If the user requests a new direction, follow it without forcing the previous architecture.
10. Keep a compact change log of what changed and why.

## Response style

Be clear, structured, and specific. Use diagrams, tables, examples, and pseudocode when they improve understanding. Avoid bloated lists that merely rename the same concept. Prioritize depth on the few ideas with the greatest expected value.

The standard for a strong answer is not that it sounds futuristic. It is that an informed team could build a small test, learn something important, and know when to stop.
