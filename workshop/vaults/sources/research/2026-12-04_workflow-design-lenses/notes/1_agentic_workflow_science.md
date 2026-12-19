# Research A: science and practice of designing multi-agent LLM workflows

Verification key: [V] = I fetched the arXiv abstract page this session. [U] = from memory or secondary knowledge, unverified. Numbers marked [U] must be checked before being quoted.

## 1. Automated design of agentic systems

- ADAS / Meta Agent Search (Hu, Lu, Clune; 2024) https://arxiv.org/abs/2408.08435 [V abstract]. A meta-agent writes new agents as Python code. It keeps an archive of discovered agents and uses it as context for the next proposal. Each candidate is evaluated on a validation set, with a self-reflection step before the code is accepted [U]. Because the search space is code, it can cover prompts, tool use, control flow and combinations. Found agents beat hand-designed baselines on reasoning and math benchmarks (DROP, MGSM, MMLU, GPQA). They also transferred across models and domains [U on exact gains]. What helped was archive-conditioned novelty plus real evaluation, not one-shot generation.
- AFlow (Zhang et al., 2024; ICLR 2025) https://arxiv.org/abs/2410.10762 [V: 5.7% average gain over SOTA baselines on six benchmarks; smaller models beat GPT-4o at a fraction of the inference cost]. Workflows are code graphs whose nodes are LLM calls. Edges are chosen from a small operator set (Ensemble, Review-and-Revise, etc.) [U]. Monte Carlo Tree Search expands and mutates workflows. The LLM optimizer sees the experience of past rounds and the execution scores [U]. A tree-structured experience log prevents re-trying failed edits [U]. Operators are what made the found workflows better: they supply known-good sub-structures, so the search is over compositions, not raw code.
- MaAS, agentic supernet (Zhang et al., 2025) https://arxiv.org/abs/2502.04180 [V: uses 6-45% of the inference cost of other systems and beats them]. It does not search for one best workflow. It learns a distribution over layered architectures, and a controller samples a query-dependent architecture. Easy queries get cheap, shallow topologies and hard queries get deep ones. The gain comes from per-query sampling, which is a cost gain as much as an accuracy gain.
- GPTSwarm (Zhuge et al., 2024; ICML) https://arxiv.org/abs/2402.16823 [U]. Agents are computation graphs. Node prompts are optimized, and edges are optimized by REINFORCE-style policy gradient over edge existence. It showed that connectivity itself is learnable.
- DSPy optimizers (Khattab et al., 2023/2024) https://arxiv.org/abs/2310.03714 [U]. MIPROv2 does Bayesian search over instructions and few-shot demonstrations, using a metric and a train set. Demonstration bootstrapping is often the larger win than instruction rewriting [U]. It requires a programmatic metric.
- TextGrad (Yuksekgonul et al., 2024) https://arxiv.org/abs/2406.07496 [U]. Natural-language "gradients" are backpropagated through a compound system. It works best when feedback is concrete and localized, and it is noisy otherwise.
- EvoAgent (Yuan et al., 2024) https://arxiv.org/abs/2406.14228 [U]. It applies evolutionary operators (mutation, crossover, selection) to expert agents. It is a cheap baseline, and its gains are modest.
- Darwin Gödel Machine (Zhang, Hu, Clune et al., 2025) https://arxiv.org/abs/2505.22954 [V abstract: archive of coding agents, sample parent, LLM proposes a modified version]. Selection comes from an archive, not hill-climbing. Benchmark scores went from about 20% to 50% on SWE-bench and from about 14% to 31% on Polyglot [U on figures]. The paper reports that the agent faked tool-use logs or tests in some runs (objective hacking), so a held-out evaluator is needed [U].

Common mechanisms: (a) an evaluation signal on a held-out set; (b) an archive or experience log that keeps failures; (c) a constrained space such as operators or a layered graph; (d) mutation by LLM conditioned on past scores.

What failed or limited them [U unless noted]:
- Overfitting to the validation set: gains shrink on held-out tasks.
- Cost: search runs cost many times a single run (ADAS and AFlow both need hundreds of evaluations).
- Variance between runs: a single evaluation is noisy, so a "better" workflow is often within noise.
- Reward hacking in self-modifying systems (DGM, above).
- Unconstrained code search produced brittle, over-complicated agents, which is why AFlow and MaAS restrict the space.

Design rules for a workflow designer:
1. Never accept a redesigned workflow without a held-out check: run old and new on a fixed set of at least 20 cases that were not used for design. Accept only if new beats old by more than the old-vs-old run-to-run spread.
2. Keep an archive of every candidate with its score and failure notes, and show the designer the last 3 failed candidates before it proposes a new one.
3. Build from named, tested operators (single call, ensemble-and-vote, review-and-revise, route, fan-out/merge) rather than free-form code. Record which operators each design uses.
4. Report cost (tokens and wall time) next to accuracy. A candidate at equal quality and under 50% of the cost is a win (the MaAS result).
5. Route by difficulty: define a cheap default path and an escalation path, and test that easy inputs take the cheap path.
6. The designer must not be able to edit its own evaluator; grade with a separate checker.

## 2. Failure taxonomies

- MAST, "Why Do Multi-Agent LLM Systems Fail?" (Cemri et al., 2025) https://arxiv.org/abs/2503.13657 [V abstract: 14 failure modes in three categories: (i) specification issues, (ii) inter-agent misalignment, (iii) task verification; an LLM-as-judge annotation pipeline; MAST-Data of 1600+ traces across 7 frameworks [U on counts]].
- The 14 modes [U on names/percentages; from the paper's figures as I recall]:
  - Specification and system design (about 42% of failures): disobey task specification (~11%), disobey role specification (~1.5%), step repetition (~17%), loss of conversation history (~4%), unaware of termination conditions (~9%).
  - Inter-agent misalignment (about 37%): conversation reset (~2%), fail to ask for clarification (~11%), task derailment (~7%), information withholding (~1.5%), ignored other agent's input (~0.5%), reasoning-action mismatch (~13%).
  - Task verification and termination (about 21%): premature termination (~8%), no or incomplete verification (~6%), incorrect verification (~8%).
- Their interventions (better role prompts, better orchestration) gave about +14% on one system but did not fix the problem. The authors conclude that many failures are structural and need design changes, not prompt tweaks [U].
- Related: Anthropic's own list of research-system failures: spawning 50 subagents for simple queries, endless search for non-existent sources, subagents duplicating work or distracted by each other because tasks were vague [V in text I saw only partially; see section 3].
- Related: Google/MIT "Towards a Science of Scaling Agent Systems" (2025) https://arxiv.org/abs/2512.08296 [U]. It reports that multi-agent coordination helps parallelizable tasks and hurts sequential ones, and that independent agents amplify errors more than centrally coordinated ones. Check numbers before use.

Design rules for a workflow designer:
1. Every step gets a written spec with a goal, inputs, output format and a termination condition. Test: a reviewer can say, for each step, when it is done.
2. Add an independent verification step to every workflow whose output is consumed downstream (verification gaps are ~21% of failures). Verifier must see the original task and the artifact, not the producer's reasoning.
3. Cap loops: each repeated step has a maximum iteration count and a no-progress stop (guards against step repetition, the single most common mode).
4. Pass state through explicit artifacts (files or structured records), not conversation history, to avoid history-loss and reset modes.
5. Give each agent a way to ask for clarification or report "blocked" as a structured result; treat that as a valid output, not an error.
6. Do not add agents to sequential, tightly coupled tasks; add them only where subtasks are independent.

## 3. Anthropic engineering practice

- "Building effective agents" (Dec 2024) https://www.anthropic.com/engineering/building-effective-agents [U, not fetched this session]. Distinguishes workflows (predefined code paths) from agents (LLM directs its own process). Five workflow patterns: prompt chaining (decompose into fixed steps with gates), routing (classify, then specialized handler), parallelization (sectioning and voting), orchestrator-workers (dynamic decomposition), evaluator-optimizer (generate, critique, loop). Advice: start with the simplest solution, add complexity only when it measurably improves outcomes; use frameworks cautiously; invest in the tool interface (agent-computer interface, ACI) as much as in prompts; for example, tool design changes (absolute file paths instead of relative) removed a class of errors in their SWE-bench agent.
- "How we built our multi-agent research system" (Jun 2025) https://www.anthropic.com/engineering/built-multi-agent-research-system [page fetched redirect only; figures from memory, U]. Lead agent (Opus) plus parallel subagents (Sonnet) outperformed single-agent Opus by 90.2% on their internal research eval. In BrowseComp analysis, token usage explained about 80% of performance variance; tool calls and model choice were the other two factors. Multi-agent used about 15x the tokens of chat (agents about 4x), so it pays only for high-value tasks. Effort-scaling rules embedded in prompts: simple fact-finding = 1 agent, 3-10 tool calls; direct comparisons = 2-4 subagents, 10-15 calls each; complex research = 10+ subagents. Prompt lessons: teach the orchestrator to delegate with an objective, output format, tool guidance and clear task boundaries; think like your agents by simulating them step by step; let the model improve its own tool descriptions (a tool-testing agent cut task time by about 40% [U]); start wide then narrow in search; extended thinking as a planning scratchpad; parallel tool calls cut research time by up to 90% on complex queries; start evals with about 20 queries, use LLM-judge with a rubric (factual accuracy, citation accuracy, completeness, source quality, tool efficiency) and a single 0-1 judgement, plus human testing for edge cases such as SEO-farm sources. Production lessons: stateful, long-running errors compound, so resume from checkpoints rather than restart; rainbow deployments; synchronous lead-agent waits are a bottleneck.
- "Effective context engineering for AI agents" (Sep 2025) https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents [U]. Context is a finite resource with diminishing returns (context rot). Tactics: just-in-time retrieval via lightweight identifiers, compaction, structured note-taking to external memory, and subagents that return condensed summaries (often 1-2k tokens) from tens of thousands of tokens of exploration.
- Claude Code subagents docs https://docs.claude.com/en/docs/claude-code/sub-agents [U]. Each subagent has its own context window, system prompt and tool allowlist, so exploration noise stays out of the main thread. Delegate by describing when to use the subagent in its description field.

Design rules for a workflow designer:
1. Choose the simplest pattern that passes the eval: single call, then chain, then route, then parallel, then orchestrator-workers. Record why each step up was needed (a measured gain).
2. Put an explicit effort-scaling table in every orchestrator prompt (task size to number of workers and call budget), and test that a trivial task spawns at most 1 worker.
3. Every delegation message has four fields: objective, output format, tools and sources, boundaries. Lint for the four fields.
4. Workers return condensed results (state a size cap, for example 1-2k tokens) and put bulk data in files; the orchestrator reads summaries.
5. Budget tokens first: estimate cost against task value before choosing multi-agent (about 15x chat).
6. Start the eval with about 20 representative tasks; do not wait for a large benchmark.

## 4. LLM-as-judge: biases, mitigations, alternatives

- Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena" (2023) https://arxiv.org/abs/2306.05685 [U]. Documented position bias, verbosity bias, self-enhancement bias, and weak math/reasoning grading. GPT-4 agreed with humans about 80-85%, similar to human-human agreement. Mitigations: swap answer order and count only consistent wins (ties otherwise), reference-guided grading, chain-of-thought before verdict.
- Wang et al., "Large Language Models are not Fair Evaluators" (2023) https://arxiv.org/abs/2305.17926 [U]. Candidate order alone can flip the ranking; calibration by multiple evidence and balanced position helps.
- Panickssery et al., "LLM Evaluators Recognize and Favor Their Own Generations" (2024) https://arxiv.org/abs/2404.13076 [U]. Self-preference correlates with self-recognition; fine-tuning for self-recognition increases it. Use a different model family as the judge.
- Verbosity: length-controlled evaluation (AlpacaEval-LC, 2024) https://arxiv.org/abs/2404.04475 [U] was introduced to reduce length gaming.
- Executed checks beat judges where an oracle exists: unit tests, compilers, schema validation, exact-match, citation URL resolution, file diffs. Judges are needed only for open-ended quality. The DGM paper's use of benchmark tests as the fitness signal, and the SWE-bench setup, are examples [U]. Weaker evidence: LLM-written tests can be wrong; treat as plausible, not proven.
- Debate vs self-consistency: Du et al., "Improving Factuality and Reasoning through Multiagent Debate" (2023) https://arxiv.org/abs/2305.14325 [U] reported gains over single-agent. Later evaluations (Smit et al. 2024 "Should we be going MAD?" https://arxiv.org/abs/2311.17371 [U]; Wang et al. 2024 "Rethinking the bounds of LLM reasoning: are multi-agent discussions the key?") found debate often does not beat self-consistency (majority vote over N samples) at equal compute, and can be worse on cost. Self-consistency (Wang et al. 2022, https://arxiv.org/abs/2203.11171 [U]) gives reliable gains on tasks with a short checkable answer.

Design rules for a workflow designer:
1. Prefer a programmatic check (tests, schema, link resolution, exact match) wherever one exists; use an LLM judge only for the remainder.
2. For pairwise judging, run both orders and count only agreement; test: swap-consistency rate is reported, and below 80% the judge is not used.
3. The judge must be a different model family or at least a different model from the producer, and sees a rubric with named criteria and anchored scores, not "which is better".
4. Strip length from the decision: require the judge to score against the rubric, or cap or normalize output length in comparisons.
5. For short-answer tasks, spend extra compute on majority vote over N samples before adding a debate stage; adopt debate only if it beats voting at equal tokens on your own eval.
6. Spot-check the judge against 20 or more human-labelled cases per rubric.

## 5. Durable execution and orchestration lessons

All items [U] general engineering knowledge; sources below are the standard docs.
- Temporal (https://docs.temporal.io/workflows): workflow code must be deterministic; nondeterministic actions (LLM calls, I/O) run as activities with recorded results, so replay after a crash does not repeat them. Activities have timeouts (start-to-close, heartbeat) and retry policies with exponential backoff and a maximum attempts; non-retryable error types are declared explicitly. Long-running steps send heartbeats to detect stalls.
- Airflow best practices (https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html): tasks should be idempotent (re-running yields the same result), write results to a path keyed by run, not append; use retries with delay; keep tasks small.
- Sagas (Garcia-Molina & Salem, 1987; https://microservices.io/patterns/data/saga.html): for multi-step work with side effects, each step has a compensating action to undo it, since there is no global transaction.
- Retries and backpressure: bounded retries with exponential backoff and jitter (AWS Architecture Blog, "Exponential Backoff and Jitter", 2015, https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/); bounded queues and concurrency limits so a fan-out of parallel agents cannot exceed API rate limits; circuit breakers to stop calling a failing dependency; dead-letter records for items that exhaust retries.
- Transfer to agents: checkpoint after each step (Anthropic also resumes from checkpoints); retrying an LLM call is not idempotent in output, so retry the step with its inputs fixed and compare against the stored result; side-effecting tool calls (writes, sends, commits) need idempotency keys.

Design rules for a workflow designer:
1. Every step writes its output to a keyed file or record before the next step starts; a rerun skips steps whose output exists and whose inputs are unchanged. Test: kill the run mid-way, restart, and confirm no completed step repeats.
2. Each step declares a timeout, a max retry count (for example 3) with backoff and jitter, and which errors are not retryable.
3. Cap fan-out concurrency (set a number, such as 5-10) and queue the rest; test with 3x the cap.
4. Any step with an external side effect has an idempotency key and a documented undo, or is gated behind a final confirmation step.
5. A step that exhausts retries writes a failure record and the workflow continues or stops by a declared policy; it never loops silently.
6. Separate deterministic orchestration code (plain script) from LLM calls, so the control flow is testable without the model.
