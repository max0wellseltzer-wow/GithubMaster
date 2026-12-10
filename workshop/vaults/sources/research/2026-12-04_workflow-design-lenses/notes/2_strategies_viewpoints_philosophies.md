# Outside-AI lenses for workflow design (from established sources; not web-re-verified)

## A. 33 STRATEGIES  (name | source | idea | RULE/LINT)
1. Jidoka | Toyota, Ohno | Machine stops itself on defect. | Every step has a machine-checkable pass/fail; a fail halts the line, never passes downstream. Lint: step with no `check` or no on_fail.
2. Andon cord | Toyota | Any worker may stop the line; stop is cheap and celebrated. | Every subagent has a structured BLOCKED/ESCALATE return distinct from DONE. Lint: output schema lacks an escalate status.
3. Poka-yoke | Shigeo Shingo | Make the wrong action impossible, not forbidden. | Enforce with schemas, allowlisted tools, read-only mounts, not prose "please don't". Lint: forbidden-action only in prompt text.
4. Kanban WIP limit | Toyota/D. Anderson | Cap in-flight work to expose bottlenecks. | Fan-out has an explicit max_concurrency and max total spawns. Lint: unbounded map.
5. Theory of Constraints | Goldratt, The Goal | Only the bottleneck sets throughput; five focusing steps. | Measure per-stage latency/cost, optimise only the slowest, put verification buffer before it. Rule: do not parallelise non-bottleneck stages.
6. Checklist, DO-CONFIRM vs READ-DO | Gawande, Checklist Manifesto | Experts do then confirm; novices read then do. | Deterministic procedures = READ-DO script; judgment work = DO-CONFIRM (agent works freely, then a confirm pass vs checklist). Keep checklists under ~9 items, at pause points.
7. Pre-mortem | Gary Klein | Assume failure already happened, list causes. | Before launch a design review lists 5 ways the run fails; each maps to a guard. Lint: no failure-mode table.
8. OODA loop | John Boyd | Speed of observe-orient-decide-act beats opponent. | Loops must re-observe real state each iteration, not trust prior plan; measure iteration time. Lint: loop body without a fresh read.
9. Commander's intent / mission command | Auftragstaktik; Moltke | Give purpose + constraints, not steps, so units adapt when plan breaks. | Each subagent prompt has: goal, why, done-criteria, hard limits, what to do when plan fails. Lint: prompt missing "purpose" or "stop condition".
10. Mise en place + brigade de cuisine | Escoffier | Prep everything before service; stations with single ownership. | Phase 0 gathers all inputs into files before fan-out; each agent owns one output path. Lint: two agents writing the same file.
11. Surgical time-out / sign-in-sign-out | WHO Surgical Safety Checklist | Whole team pauses before irreversible act to confirm patient, site, procedure. | Human or verifier gate immediately before any irreversible/external action (push, delete, send, spend). Lint: irreversible tool call with no preceding gate.
12. Crew Resource Management | Aviation (United 173) | Juniors must voice concerns; captains must invite them; read-back. | Orchestrator must read back subagent claims against evidence; subagents prompted to report doubts. Rule: require a "concerns" field.
13. Chaos engineering | Netflix, Basiri | Inject faults in production to prove resilience. | Test workflow with injected failures (agent timeout, malformed JSON, empty result). Lint: no failure-path test.
14. Mutation testing | DeMillo/Lipton; PIT | Test the tests by planting bugs. | Validate a verifier by feeding it a known-bad artefact; it must reject. Rule: every reviewer has a seeded-defect fixture.
15. Property-based testing | QuickCheck, Hughes | Assert invariants over generated inputs, not examples. | Verifiers check properties (schema valid, counts conserve, ids unique, citations resolve), not exact text. Lint: equality-to-golden-string checks on LLM output.
16. Canary release | SRE practice | Ship to 1% first, compare, then widen. | Run workflow on 1-2 items before the full fan-out; gate on result sanity. Lint: fan-out N>5 with no pilot.
17. A/B test | Kohavi, Trustworthy Online Controlled Experiments | Change one variable, randomise, pre-register metric. | Compare prompt/model variants on same inputs with a fixed metric before adopting. Rule: one change per iteration.
18. Double diamond | UK Design Council | Diverge then converge, twice: problem then solution. | Separate "what is the question" from "what is the answer"; don't fan out solutions before problem is validated. Rule: phase 1 outputs a problem statement a human/agent confirms.
19. Wardley mapping | Simon Wardley | Position components by maturity; build what is novel, buy commodity. | Use deterministic code/CLI for commodity steps, LLM only where novel/fuzzy. Lint: LLM call that a regex/jq would do.
20. Red teaming | Military; Zenko | Dedicated adversary with permission to break the plan. | Verifier is a different agent/prompt/model than author, told to find faults; success = faults found. Lint: author and reviewer share context.
21. Delphi method | RAND, Dalkey | Anonymous independent estimates, feedback, revise rounds. | Fan-out experts answer blind, then see aggregate, then revise once; stop when spread shrinks. Rule: cap at 2-3 rounds.
22. Wisdom-of-crowds conditions | Surowiecki | Independence, diversity, decentralisation, aggregation all required. | Vote only across agents with distinct prompts/seeds/models and no shared scratch; otherwise correlated errors. Lint: N identical prompts voting.
23. Ensemble methods (bagging/boosting/stacking) | Breiman; Freund-Schapire | Many weak diverse learners beat one; boosting focuses on errors. | Re-run only on items prior pass failed (boost); bag by sampling inputs. Rule: retry targets failures, not everything.
24. Monte Carlo Tree Search | Coulom; AlphaGo | Allocate budget to promising branches, explore/exploit. | Fan-out in rounds: cheap probes, then spend remaining budget on top-k branches. Rule: successive halving with explicit budget.
25. Simulated annealing | Kirkpatrick 1983 | Accept worse moves early, cool over time. | Revision loops start broad (large edits), narrow (small edits) as iterations pass; temperature schedule is explicit.
26. Negative selection (immune system) | Forrest; Burnet | Define "self"; flag anything that does not match, rather than enumerating threats. | Validate outputs against an allowlist of expected shape/claims; reject unknown, not just known-bad.
27. Stigmergy | Grassé; ant colony optimisation, Dorigo | Agents coordinate through marks in shared environment, not messages. | Blackboard/files as coordination: agents read/write a shared state dir, orchestrator doesn't relay content. Rule: pass paths, not payloads.
28. Evolutionary algorithms | Holland | Population, mutate, select by fitness. | Fitness function must exist before the loop; keep elitism (best-so-far survives). Lint: refine loop that can return worse than best seen.
29. Conway's law | Melvin Conway 1968 | System structure mirrors communication structure. | Agent boundaries become interface boundaries; split agents along data contracts, not topics. Rule: each handoff has a typed schema.
30. Gall's law | John Gall, Systemantics | Working complex systems evolve from working simple ones. | Ship 1 agent + 1 verifier end-to-end first; add fan-out only after the thin slice passes.
31. Goodhart's law | Goodhart; Strathern | Measure used as target stops measuring. | Never let the generator see the exact grader/rubric tokens it is scored by; rotate/hide holdout checks. Lint: verifier criteria pasted into author prompt.
32. Requisite variety | Ross Ashby | Controller needs as much variety as the disturbances. | Router/verifier must cover input classes seen; log "unhandled class" and add handlers; give a catch-all path to a human.
33. Storyboard / orchestral score | Disney; conductor's score | Whole piece laid out visibly with timing before production; parts extracted from one score. | Workflow has a single declarative plan (DAG file) readable in one screen; per-agent prompts are generated from it. Lint: orchestration logic scattered across prompts.
(Reserve: game playtesting = watch a naive user without helping; Montessori prepared environment = shape the setting so the right action is easiest -> pre-stage files, tools, examples for subagents.)

## B. 11 VIEWPOINTS (3 questions each)
1. The runner (executes it today): What exactly do I type? What does success look like on screen? What do I do when it hangs?
2. Reader of results: What is the answer in the first line? How sure is it and why? What did you not check?
3. Budget holder: What is the worst-case cost and who capped it? Which steps add cost but no quality? What is cost per accepted result?
4. The attacker: What input can hijack an agent (prompt injection in fetched text)? What can a hijacked agent reach? What leaves the machine?
5. Future maintainer: Why is each step here (rationale recorded)? What breaks if I change a model/prompt? Where are the tests?
6. Subagent seeing only its prompt: Do I know the goal, inputs, output format, and when to stop? What can I not see that I'd need? Can I say "I can't"?
7. The auditor: Can I replay this run from logs? Who approved what, when? Is every claim traceable to a source artefact?
8. The newcomer: Can I tell what this does in 2 minutes? What is the one command to start? Where are names defined?
9. Operator at 3am: How do I know it's stuck vs slow? How do I stop it safely and resume? What is the rollback?
10. Skeptic scientist: What would falsify the result? Is the verifier independent of the author? Were failures counted, or only successes reported?
11. Artist/delight: What is the elegant minimal version? What would make the output a pleasure to read? What can be removed without loss?

## C. 7 PHILOSOPHIES
1. Popper falsificationism (Logic of Scientific Discovery): trust claims that survived serious attempts to refute. Feature for: adversarial verifier whose job is to disprove; claims carry the test that could fail. Against: "looks good" LLM self-approval.
2. Pragmatism (Peirce, James): meaning = practical effects. Feature for: acceptance by running the thing (tests, build, lint, executing the query), not by reading it. Against: purely textual review of code.
3. Stoic dichotomy of control (Epictetus): act on what you control, accept the rest. Feature for: retries/timeouts/fallbacks for flaky external calls, pin versions, treat model nondeterminism as weather, control inputs/validation instead. Against: prompt-tuning to eliminate randomness.
4. Taoist wu wei / via negativa (Laozi; Taleb on subtraction): effective by not forcing; improve by removing. Feature for: deleting steps, default to no agent; a design review must propose one step to cut. Against: adding a reviewer to patch each past failure.
5. Kaizen (Imai; Toyota): small continuous fixes from the people at the work. Feature for: every run emits a short lessons record; recurring failure -> one change to workflow, tracked. Against: big-bang rewrites.
6. Unix philosophy (McIlroy): small programs, do one thing, text interfaces, compose. Feature for: single-purpose agents with file/JSON in-out, pipe-able, each independently runnable. Against: one mega-prompt agent.
7. Bayesian epistemology / antifragility (Jaynes; Taleb): update beliefs on evidence; gain from volatility. Feature for: confidence carried as numbers, weak evidence doesn't flip a decision; failures logged and fed back to improve (post-mortem hooks); small bounded bets with capped downside. Against: binary pass/fail with single-sample verdicts.
(Also: Occam -> prefer fewest agents explaining the need; wabi-sabi -> accept "good enough" output, don't loop for polish.)

## TOP 12 MOST ACTIONABLE (ranked)
1. Independent, adversarial verifier (red team + Popper + CRM): different prompt/context from author; seeded-defect test for the verifier (mutation testing).
2. Gate before irreversible actions (surgical time-out) + poka-yoke by tool permission, not prose.
3. Commander's-intent prompts: goal, why, done-criteria, limits, escalate path (subagent viewpoint).
4. Canary then fan-out; hard caps on concurrency, spawns, cost (kanban WIP, budget holder).
5. Typed handoff schemas with BLOCKED/ESCALATE status (Conway, andon, jidoka).
6. Pass paths not payloads; shared state dir as blackboard (stigmergy, Unix).
7. Thin end-to-end slice first (Gall); one change per iteration (A/B).
8. Diversity before voting: no identical-prompt ensembles (Surowiecki, ensemble).
9. Deterministic code for commodity steps, LLM only for fuzzy ones (Wardley, via negativa).
10. Property/invariant checks over golden strings (property testing, pragmatism).
11. Loops: fresh observation each pass, explicit fitness, keep best-so-far, bounded rounds, shrinking edit size (OODA, evolutionary, annealing, Delphi).
12. Pre-mortem table + failure-injection tests + replayable logs (pre-mortem, chaos, auditor, 3am operator).
Lint ideas: no check/on_fail; unbounded map; shared writer path; irreversible call without gate; author/reviewer same context; verifier criteria in author prompt; loop without max iterations or best-so-far.
