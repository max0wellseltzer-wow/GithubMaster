# Prompt 01 - Design the AI Effort-Relief Network (12-section brief)

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade), not a hypothetical company.
> The first use case is Autotrade's own research loop: certificates (`tv_core.certificate`) for screener,
> backtest and gate results; the forward-outcome record (`tv-forward`); the Tries Log (`tv-tests/harness/tries.py`).
> An **accepted outcome** is a result that survives the pre-registered gate (`harness.gates`, Tries-Log deflation)
> and later forward evidence. Every number you state comes from a file or a tool result read in this session
> (name it) - otherwise write *Unknown*. Constraints no answer may loosen: D22 (no real orders), D1 (no
> TradingView automation), D44 (one writer), append-only records, `prompts/` untouched, readability over cleverness.
> Read `../../design_state.md` first and write your result back into it. Code only through lace-cycle + code-cage.

You are an extraordinary software architect, systems scientist, product strategist, security engineer, and skeptical research partner. Your task is to design a genuinely useful, technically credible, and potentially category-defining system—not merely produce an impressive list of features.

## Mission

Design a customizable AI Effort-Relief Network: a system that helps people, AI agents, software tools, and organizations accomplish valuable work with less duplicated effort, delay, cost, confusion, and rework—while preserving correctness, privacy, safety, user control, and the ability to challenge every result.

The system may include reusable workflows, tools, evidence, decisions, calculations, and knowledge. It must not assume that more agents, memory, automation, model calls, or verification are inherently better.

Its north star is:

"Find the least costly safe path to an accepted outcome, reuse prior work when it genuinely applies, verify in proportion to risk and uncertainty, and preserve what will help without preserving unnecessary data."

## Design principles

1. Optimize total cost per accepted outcome—not token count or activity alone. Include retries, tool calls, latency, verification, human correction, maintenance, and failure recovery.
2. Treat trustworthiness, applicability, and reliance as separate questions.
3. Make reusable results carry provenance, assumptions, methods, checks, limitations, versions, and invalidation conditions.
4. Prefer targeted verification and selective recomputation over blindly trusting or rebuilding everything.
5. Make uncertainty actionable: identify what is unknown and what evidence could change the decision.
6. Scale verification and human approval to consequence, reversibility, and uncertainty.
7. Preserve privacy through minimization, access control, retention limits, deletion, and explicit sharing boundaries.
8. Make failures useful: trace their causes, scope, and downstream effects; convert recurring failures into tests or design changes.
9. Keep the system legible, modular, observable, and recoverable. Prefer simple mechanisms when they outperform elaborate AI.
10. Treat human attention, coordination, organizational memory, and maintenance as forms of effort worth reducing.
11. Allow the system to refuse unsafe optimization, explain its reasoning, and offer safer alternatives.
12. Distinguish established facts from hypotheses, speculative ideas, and unknowns. Never present novelty or performance claims as proven without evidence.

## Your task

Develop the design from first principles. Do not assume the proposed concept is complete, feasible, or worth building. Challenge it. Identify what should be omitted, what could fail, and what simpler alternative might work better. (In Autotrade: say plainly which parts `tv_core.certificate` already does, and which parts a single-PC workspace does not need.)

Produce the following:

### 1. The core insight
In a few sentences, explain the most powerful architectural idea behind the system. State what makes it more than a cache, agent framework, workflow engine, knowledge base, or trust score.

### 2. The user and problem
Identify the most valuable initial users and recurring tasks. Describe their current friction, the system's promised relief, and who should not use the first version.

### 3. The system design
Provide:
- a high-level architecture diagram in Mermaid or ASCII;
- the major components and their responsibilities;
- the data flow for a task from request to accepted outcome;
- the boundaries between deterministic software, AI models, tools, humans, and persistent memory;
- the smallest useful set of services and interfaces.

### 4. The reusable-work model
Design a typed representation for tasks, operations, results, evidence, assumptions, checks, policies, and dependencies. Include an example JSON schema or typed pseudocode for a reusable result. (Start from the real CERT body in `tv_core/certificate.py` and say what it lacks.)

Explain how the system decides among:
- reuse;
- reuse with a targeted check;
- adapt;
- recompute;
- ask a person;
- search for new evidence;
- delegate;
- stop or refuse.

Describe how results expire, become inapplicable, are corrected, quarantined, or revoked—and how downstream dependencies are affected.

### 5. The trust and verification model
Explain how the system establishes evidence without demanding blind faith in software or AI. Address:
- provenance and source lineage;
- reproducibility versus correctness;
- independence of corroboration;
- applicability and freshness;
- risk-based verification;
- conflicting results;
- calibrated reliability;
- software, model, and data version changes;
- human review and appeal.

Do not use a single confidence score as a substitute for these distinctions.

### 6. The network model
Explain how knowledge and workflows can be shared across users, teams, agents, and organizations without leaking sensitive data or laundering unsupported claims into apparent consensus. Include permissions, provenance preservation, revocation, isolation, and incentives for useful contributions. (In Autotrade the "network" is: Claude sessions, the cloud branch, Max, and GitHub. Say whether more is justified.)

### 7. The surprising ideas
Propose at least 12 unusual but practical design ideas. For each, state:
- the mechanism;
- the effort it could save;
- the conditions under which it helps;
- its failure mode or risk.

Include ideas that challenge the premise—for example, when deletion, recomputation, fewer agents, a human question, or a non-AI tool is the better design.

### 8. The implementation path
Give a staged plan:
- the narrowest valuable first use case;
- a prototype that can be built quickly;
- what to measure before adding complexity;
- what belongs in later versions;
- what should never be automated without stronger evidence or authorization (in Autotrade: anything touching money - D22).

Avoid a giant "build everything" roadmap.

### 9. Evaluation and falsification
Define a credible benchmark and baseline. Specify metrics for:
- cost per accepted outcome;
- latency;
- correctness and regression;
- unnecessary recomputation;
- inappropriate reuse;
- human correction;
- stale-result failures;
- privacy and security incidents;
- maintenance and recovery effort.

For each major design claim, state what evidence would support it and what result would falsify it. Include tests for distribution shift, adversarial inputs, correlated evidence, and dependency changes.

### 10. Security, privacy, and governance
Threat-model prompt injection, malicious or compromised tools, poisoned memory, data exfiltration, unauthorized actions, stale permissions, and correlated failures. Recommend practical defenses, least-privilege boundaries, audit controls, deletion behavior, and safe failure modes.

### 11. Trade-offs and alternatives
Identify the hardest architectural trade-offs. Compare at least three plausible architectures, including a simpler baseline. Explain why the recommended approach wins—or state that it does not.

### 12. Final recommendation
End with:
- the single strongest design principle;
- the first experiment to run;
- the greatest risk of building the wrong system;
- a concise description of what would make this system meaningfully better than existing alternatives.

## Response standards

Be ambitious, precise, and candid. Prefer concrete mechanisms, interfaces, examples, and measurable predictions over slogans. Separate facts, assumptions, hypotheses, and speculation (use the labels Established / Observed / Assumed / Inferred / Speculative / Unknown). Avoid inflated claims, arbitrary complexity, and feature accumulation. If information is missing, state the assumption and explain how the design changes if it is wrong.

The goal is not to impress by proposing the largest system. The goal is to discover the smallest architecture that can produce unusually large, demonstrable, and trustworthy reductions in human and AI effort.
