# Weave: harnesses from outside, mixed with GHM's own pieces and 60 brain skills (2026-12-18)

Max asked for this (2026-12-14): "activate a combination, system or hybrid of harnesses and protocols ... invent 44 new ways of using them ... use at least 7 harness ... probably 33 favorites or more ... tune the presets, and all newly made presets ... at least 55 /skills".

What is here, in order: the 6 new presets (built and checked) / 70 harnesses (40 from outside, 30 from inside GHM) / the 44 ways / the 60 skills, and where each is used / what tuning found / what is still open.

Earlier work this extends rather than repeats: `SPARK.md` (6 presets drawn from 44 skills), `FAVOURITES.md` (33 arms ranked by bench rows), `workshop/research/2026-12-18_hybrids/` (GHM's own tools crossed with each other). The new part here is mechanisms taken from OUTSIDE harnesses.

## 1. The 6 new presets (family weave)

Each one passed `presetGHM.py --selftest` (228 presets OK) and was applied to a fresh scratch repo with exit 0. Applying them caught one real bug: `compact.seal` refuses to install unless `packet.handbrief` comes first, and `--selftest` does not check that order. None of the 6 has been benched yet (`measured: not measured`).

| preset | idea in one line | outside harnesses mixed in |
|---|---|---|
| `weave-ralph` | a session stops only when its done-check prints OK; its state lives in PLAN.md | Ralph loop, ralph-loop plugin, Letta |
| `weave-reflexion` | every failure leaves a one-line lesson (rejected.py) that comes back at the next start | Reflexion, blameless postmortems |
| `weave-pruner` | cleanup that only takes away: each cut is proved unused and the diff is net-negative | Aider, SWE-bench, code-simplifier |
| `weave-riffle` | a test is shaken (shuffled, repeated, changed harmlessly) before anyone trusts it | Inspect AI, SWE-bench, teeth |
| `weave-jury` | a decision is a vote: 3 blind options, judged in both orders, with every comparison counted | self-consistency, LLM-as-judge, Tree of Thoughts |
| `weave-map` | the code graph comes before any file; the key text goes first and last | Aider repo map, Agent Skills |

Try one: `python loadout/presets/presetGHM.py show weave-ralph`, then `apply weave-ralph <repo>`.

## 2. 70 harnesses and protocols

### 40 from outside (38 checked against a primary source on 2026-12-18; Cursor and Amp could not be reached)

| # | name | kind | its one distinct mechanism | source |
|---|---|---|---|---|
| 1 | Claude Code | harness | Lifecycle hooks (PreToolUse, PostToolUse, SessionStart, Stop, PreCompact…) run shell commands; exit code 2 blocks the action | https://code.claude.com/docs/en/hooks |
| 2 | Claude Agent SDK | harness | Claude Code's agent loop as a library; Python hook functions and an `allowed_tools` permission allowlist | https://github.com/anthropics/claude-agent-sdk-python |
| 3 | OpenAI Codex CLI | harness | OS-level sandbox binary per platform (codex-linux-sandbox) combined with approval modes | https://github.com/openai/codex |
| 4 | Aider | harness | Repo map: a condensed map of the whole codebase sent each turn; every edit is a git commit | https://github.com/Aider-AI/aider |
| 5 | OpenHands | harness | Software Agent SDK (Python/TS/REST) and a control center that runs any ACP agent on local, remote or cloud backends | https://github.com/All-Hands-AI/OpenHands |
| 6 | SWE-agent | harness | Agent-Computer Interface: purpose-built commands for the model, whole agent set by one YAML file | https://github.com/SWE-agent/SWE-agent |
| 7 | mini-swe-agent | harness | About 100 lines; bash is the only tool; history is append-only, no tool-calling API | https://github.com/SWE-agent/mini-swe-agent |
| 8 | Goose | harness | Extensions are MCP servers; custom "distros" bundle providers and extensions; can run as an ACP server | https://github.com/block/goose |
| 9 | Cline | harness | Human approves each tool step; it watches linter and compiler errors and runs headless for CI | https://github.com/cline/cline |
| 10 | Roo Code | harness | Modes (Code/Architect/Ask/Debug/custom), each with its own prompt and tool permissions | https://github.com/RooCodeInc/Roo-Code |
| 11 | Continue | harness | Config-driven agent shared across CLI, VS Code and JetBrains; repo now read-only | https://github.com/continuedev/continue |
| 12 | Cursor agent | harness | (unverified) In-IDE agent with codebase embeddings index and project rules files | https://cursor.com/docs (host blocked) |
| 13 | Gemini CLI | harness | Extensions bundle prompts, MCP servers, commands, hooks, subagents and skills into one installable package | https://github.com/google-gemini/gemini-cli/blob/main/docs/extensions/index.md |
| 14 | OpenCode | harness | Open-source client/server agent with switchable primary agents (build/plan) | https://github.com/sst/opencode |
| 15 | Amp | harness | (unverified) Sourcegraph agent with an "oracle" second-model subagent and shared threads | https://ampcode.com (host blocked) |
| 16 | Pi | harness | Deliberately minimal harness: no subagents or plan mode by default; you add them via extensions, skills, prompt templates or RPC | https://github.com/badlogic/pi-mono |
| 17 | OpenAI Agents SDK | harness | Handoffs between agents plus input/output guardrails as first-class parts | https://github.com/openai/openai-agents-python |
| 18 | LangGraph | harness | Durable execution: graph state is checkpointed so runs resume exactly where they failed | https://github.com/langchain-ai/langgraph |
| 19 | AutoGen / AG2 | harness | Multi-agent conversation (ConversableAgent, GroupChat); AutoGen archived, AG2 continues | https://github.com/ag2ai/ag2 |
| 20 | CrewAI | harness | Role/goal agents in "Crews", plus event-driven "Flows" for exact control | https://github.com/crewAIInc/crewAI |
| 21 | DSPy | harness | Declarative signatures and modules whose prompts and weights are tuned by optimizers, not written by hand | https://github.com/stanfordnlp/dspy |
| 22 | smolagents | harness | CodeAgent: the model writes its actions as Python code, not JSON tool calls; core is about 1k lines | https://github.com/huggingface/smolagents |
| 23 | Pydantic AI | harness | Agent loop typed end to end, with validated structured output; Pydantic Evals grades tool-call paths | https://github.com/pydantic/pydantic-ai |
| 24 | Letta (MemGPT) | harness | Agent edits its own stored memory, which persists across sessions | https://github.com/letta-ai/letta |
| 25 | MCP | protocol | Standard way to expose tools, resources and prompts from servers to any agent client | https://github.com/modelcontextprotocol/modelcontextprotocol |
| 26 | A2A | protocol | Opaque agents find each other through "Agent Cards" and work together on long-running tasks | https://github.com/a2aproject/A2A |
| 27 | ACP (Agent Client Protocol) | protocol | Standard messages between code editors and coding agents, so any editor can drive any agent | https://github.com/zed-industries/agent-client-protocol |
| 28 | AGENTS.md | protocol | A README for agents: one predictable file in the repo, read by many tools | https://github.com/openai/agents.md |
| 29 | Agent Skills (SKILL.md) | protocol | Folder with a SKILL.md (name and description frontmatter), loaded only when relevant, with bundled scripts | https://github.com/agentskills/agentskills |
| 30 | Ralph Wiggum loop | loop | `while :; do cat PROMPT.md \/ claude; done`: fresh context each pass, state kept in IMPLEMENTATION_PLAN.md | https://github.com/ghuntley/how-to-ralph-wiggum |
| 31 | ralph-loop plugin | loop | A Stop hook catches the attempt to exit and re-feeds the prompt until a completion promise appears | https://github.com/anthropics/claude-plugins-official/tree/main/plugins/ralph-loop |
| 32 | ReAct | loop | Reasoning steps and tool actions alternate in one trace | https://github.com/ysymyth/ReAct |
| 33 | Reflexion | loop | After a failure, the agent writes a verbal self-critique to memory and retries with it | https://github.com/noahshinn/reflexion |
| 34 | Tree of Thoughts | loop | Branching search over partial "thoughts" that are scored by the model and backtracked | https://arxiv.org/abs/2305.10601 |
| 35 | Self-consistency | loop | Sample many reasoning paths and take a majority vote on the final answer | https://arxiv.org/abs/2203.11171 |
| 36 | LLM-as-judge | eval | A strong model grades or compares outputs; the paper measures its biases (position, verbosity) | https://arxiv.org/abs/2306.05685 |
| 37 | Voyager | loop | Growing library of verified executable code skills, retrieved by embedding and driven by a curriculum | https://github.com/MineDojo/Voyager |
| 38 | Inspect AI | eval | Dataset → solver → scorer pipeline, more than 200 prebuilt evals, sandboxed agent tools | https://github.com/UKGovernmentBEIS/inspect_ai |
| 39 | SWE-bench harness | eval | Apply the model's patch in a per-instance Docker image and run the repo's own tests | https://github.com/SWE-bench/SWE-bench |
| 40 | Terminal-Bench / Harbor | eval | Task dataset plus a harness that connects the agent to a terminal sandbox; Harbor runs version 2.0 | https://github.com/laude-institute/terminal-bench |

The 5 mechanisms most worth taking for GHM:
1. **Stop-hook completion promise (ralph-loop):** refuse to stop until a stated check passes, such as a verify command printing OK, then re-feed the task.
2. **Fresh context with state in a file (Ralph, Letta):** keep progress in one plan file, so each session or loop pass starts clean and survives compaction.
3. **Progressive disclosure (Agent Skills, Aider repo map):** send only names, descriptions and a condensed map at start; load the full text when needed. This keeps the start load small.
4. **Reflexion memory on failure:** when a hook blocks something or a check fails, write a one-line lesson that is shown again at the next start.
5. **Modes as presets (Roo Code, Gemini extensions):** one named bundle of prompt, allowed tools, hooks and skills that can be switched on and off as a unit.

Changed by 2026-12 (seen in the sources): AutoGen is archived and AG2 carries it on. METR now uses Inspect instead of its Task Standard. The Continue repo is read-only. Gemini CLI is for enterprise only, and other users moved to Antigravity CLI. Ralph ships as Anthropic's `ralph-loop` plugin, built on a Stop hook.

### 30 from inside GithubMaster

| # | name | path | what it does |
|---|---|---|---|
| 1 | deny.base | preset piece, path not located | blocks dangerous commands and writes in every rhythm preset |
| 2 | trim.pointer | preset piece, path not located | shortens long output and leaves a pointer to the full text |
| 3 | cache.keep | .claude/hooks/cache_keep.py | keeps the prompt-cache prefix identical across turns |
| 4 | goal.line | .claude/hooks/goal_line.py (name) | keeps the session's one goal line in view |
| 5 | shutdown.stub+ask | .claude/hooks/shutdown_stub.py | writes a shutdown note that the next session reads |
| 6 | budget.fresh | preset piece, path not located | fresh-start budget for a session |
| 7 | packet.state | .claude/hooks/state_packet.py | returns the Stop packet as context after compaction |
| 8 | packet.handbrief | preset piece, path not located | hand-brief packet passed to the next session |
| 9 | compact.window | preset piece, path not located | context-window compaction step |
| 10 | compact.seal | loadout/kits/remember/compact/compact.seal/compact_seal.py | tells owner to /clear once past GHM_SEAL_AT tokens |
| 11 | compact_keep | .claude/hooks/compact_keep.py | returns the owner's typed words verbatim after compaction |
| 12 | fresh_start | .claude/hooks/fresh_start.py (name) | start-of-session setup |
| 13 | idle_handoff | .claude/hooks/idle_handoff.py (name) | writes a handoff when the session goes idle |
| 14 | plan_guard | .claude/hooks/plan_guard.py (name) | guards plan-mode edits |
| 15 | read_ledger | .claude/hooks/read_ledger.py (name) | records what files were read |
| 16 | rejected | .claude/hooks/rejected.py (name) | records rejected approaches |
| 17 | save_ladder | .claude/hooks/save_ladder.py (name) | staged save reminders |
| 18 | memory / memory_cloud | .claude/hooks/memory.py, memory_cloud.py (name) | local and cloud memory hooks |
| 19 | fractal / fractal_rules | .claude/hooks/fractal.py, fractal_rules.py (name) | fractal rule loop |
| 20 | subagent_start | .claude/hooks/subagent_start.py (name) | runs at subagent start |
| 21 | apex-/lean- reader and worker | .claude/agents/{apex,lean}-{reader,worker}.md | four subagents; apex pair costs 449 B of start text |
| 22 | opsGHM.py | workshop/build/opsGHM.py | workflow operators: scout, hunt, fan, refute, bracket, critic, act, prove, sweep, plus gate, dedup, canary, ledger, report |
| 23 | flowGHM.py | workshop/build/flowGHM.py | lints and dry-runs a workflow .js before spending tokens |
| 24 | recipes/ | workshop/build/recipes/ | 20 recipe notes, e.g. contest, bet-then-settle, waves-of-cards, vary-a-preset |
| 25 | benchGHM.py | workshop/bench/benchGHM.py | pair and stack bench; --startgate checks start-byte budgets |
| 26 | tuneGHM.py | workshop/bench/tuneGHM.py | tuning readout over bench sheets |
| 27 | armsGHM.py | workshop/bench/armsGHM.py (name) | bench arm tooling |
| 28 | presetGHM.py | loadout/presets/presetGHM.py | lists, shows, applies and restores presets |
| 29 | everywhereGHM.py | loadout/presets/everywhereGHM.py | applies one preset to every folder via a SessionStart hook |
| 30 | kits / stacks / ghm chain | loadout/kits/ (find, guide, limit, mirror, remember, shrink, test, watch); loadout/stacks/ (e.g. full, frugal); CONTRACT.md | kits are pieces by kind; stacks add pieces; chains are saved multi-step buttons |

## 3. 44 ways to use them together

Status words: **preset X** = written into that preset's steps; **USED** = done for real in this session; **exists** = GHM already has it; **idea** = not built yet.

| # | way | harnesses mixed | skills | what it does | status |
|---|---|---|---|---|---|
| 1 | Completion promise | ralph-loop Stop hook + Claude Code hooks | check-script-honesty, kaizen | `done:` check must print OK before stop | preset weave-ralph |
| 2 | Plan-file amnesia | Ralph fresh context + Letta self-edited memory + compact.seal | declared-count | /clear at the seal line costs nothing: PLAN.md holds the state | preset weave-ralph |
| 3 | Lesson ledger | Reflexion + rejected.py | postmortem-writing | every failure leaves one line that comes back at the next start | preset weave-reflexion |
| 4 | Owner first | SWE-agent's interface for the model + bench exams | failing-test-ownership, test-fixing, triage-dependency-order | name CODE, TEST or ENV before any edit | preset weave-reflexion |
| 5 | Loud failures | Pydantic AI typed output + deny.base | silent-failure-hunter, python-error-handling, python-type-safety | a broad except is a hidden failure: surface it | preset weave-reflexion |
| 6 | Net-negative cleanup | Aider commit-per-edit + graphify callers | pruner, code-simplifier | a cut stays only if callers are empty and the diff shrinks | preset weave-pruner |
| 7 | Archive receipt | git branches as cold storage | archive-before-delete | delete only what a branch holds, matched by hash | USED this session: workshop/archived tree bbd9bd12 matched on both branches before removal |
| 8 | Atavism alarm | git history + checkup's `retired` check | atavism-check | a deleted line that comes back is flagged | idea; `retired` is its sibling |
| 9 | Name truth | Roo Code modes (one job a mode) | naming-analyzer, clean-code | a name that disagrees with behaviour is renamed, not commented | preset weave-pruner |
| 10 | Lint after every edit | Cline watches linter errors | lint-and-validate, python-code-style, shellcheck-configuration | ruff on the changed path before the next edit | preset weave-pruner |
| 11 | Red-green proof | SWE-bench harness + teeth | bats-testing-patterns | a test must fail without the fix and pass with it | preset weave-riffle |
| 12 | Riffle exam | Inspect AI dataset/solver/scorer + bench exams | riffle-order | shuffle exam question order to find graders that depend on order | idea |
| 13 | Flake k-of-n | bench --runs | flaky-test-verdict | a bench verdict is k of n, like a flaky test (benchGHM.MIN_CASES agrees) | preset weave-riffle; bench already holds MIN_CASES |
| 14 | Brittle shake | selftests + PYTHONHASHSEED | brittle-test-audit | harmless changes must not fail a test | preset weave-riffle |
| 15 | Fake secrets | guard tests | fake-secret-sentinels | long FAKE_KEY_ values, absent where they must be | preset weave-riffle |
| 16 | Framework sniff | Terminal-Bench task harness | test-detect | find the test runner from config, run only targets | preset weave-riffle |
| 17 | Two-order judge | LLM-as-judge (position bias) | code-review-checklist | grade A-B and B-A; a flip is a tie | preset weave-jury |
| 18 | Majority tune | self-consistency + tuneGHM | experimental-design | tune keeps a value only if it wins most rounds, not on the mean | idea for tuneGHM |
| 19 | Multiplicity tax | FAVOURITES.md ranking | statistical-claim-multiplicity | count every arm tried; Benjamini-Hochberg on the favourites list | idea |
| 20 | Pre-registered tune | METR task standard + tune --plan | extractor-holdout-score | hash the tune plan before runs; rows count only under that hash | idea |
| 21 | Tree bracket | Tree of Thoughts + opsGHM bracket/refute | sharp-edges | branch 3 designs, prune by refutation | preset weave-jury |
| 22 | Map first | Aider repo map + graphify | tool-design | find through the graph, then a line range | preset weave-map |
| 23 | Progressive start | Agent Skills (SKILL.md) + start-load budget | skill-lint | names at start, full text when used | preset weave-map; GHM start budgets |
| 24 | Edges of attention | context-window-management + packet.handbrief | context-window-management | goal first, done-check last in every brief | preset weave-map |
| 25 | Hook price tag | Claude Code hooks + start-load gate | hook-cost-ledger, hook-unwire | start text no reply acts on is listed DROP? | preset weave-map; idea for a tool |
| 26 | Split the rules file | AGENTS.md convention | agent-md-refactor | contradictions first, then essentials at root, the rest linked | idea; CLAUDE.md is Max's, so a proposal only |
| 27 | Modes as presets | Roo Code modes + presetGHM apply <type> | kaizen | switch type, pieces stay | exists: rhythm presets |
| 28 | One-box preset | Gemini CLI extensions + Goose distros | hook-preflight, hook-development | a preset shipped as one plugin | idea |
| 29 | Piece cards | A2A Agent Cards + PIECES.md | schema-contract, python-configuration | each piece publishes needs/gives/cost as checked fields | idea |
| 30 | Any editor | ACP (Agent Client Protocol) + ghm | modern-python | ghm drives presets from any ACP editor | idea |
| 31 | Bash-only arm | mini-swe-agent + smolagents CodeAgent | performance-profiling | bench a bash-only arm: do tools cost more than they save? | idea (bench arm) |
| 32 | 100-line floor | mini-swe-agent | python-performance-optimization | every preset benched against a 100-line harness | idea |
| 33 | Durable rounds | LangGraph checkpoints + tune_loop.sh | declared-count | one arm per round; a dead loop resumes at the next unsaved arm | BUILT this session (tune_loop.sh); still loses the round that was running |
| 34 | Learned workflows | DSPy optimizers + tuneGHM | prompt-regression-suite | workflow lines tuned against the bench, not written by hand | idea |
| 35 | Verified library | Voyager skill library + skill-verdict | skill-lint | a skill enters only after its eval passes | exists in part: skill-verdict |
| 36 | Guard handoffs | OpenAI Agents SDK guardrails + deny.base | agent-bypass-list | a refusal hands the case to a reviewer agent | idea |
| 37 | Sandbox per arm | Codex OS sandbox + bench copies | check-under-concurrent-writers | each arm in its own copy: the copy stops being a hidden variable | idea (memory fact 2026-12-13) |
| 38 | Approval ladder | Cline per-step approval + save.ladder | commit-work | the more unsaved lines, the more the session must save first | exists: save.ladder |
| 39 | Bypass audit | deny.base | agent-bypass-list, block-no-verify-hook | for each guard write the narrowest bypass and test it | idea; no-verify is already caught (save_ladder, hookkit) |
| 40 | Secret gate | commit gate | staged-secret-scan, semgrep, sarif-parsing | scan staged blobs for key shapes before push | USED this session before each commit |
| 41 | Honest helpers | subagents + reader agents | agent-report-length-check | every path a helper names is checked to exist | USED this session: 60/60 skill paths checked |
| 42 | Sleep before delete | somnologist + worktrees | worktree-cleaner, scratch-clean | ask before every removal, re-check right before | USED this session: sleepers listed for Max, none removed |
| 43 | Memory hygiene | Letta + memory.py | memory-prune, dead-line-sweep | read-only scan for dangling links and dead lines | idea |
| 44 | Leaves-out as decision | presets' leaves_out field | architecture-decision-records, create-pr, git-time-order | each preset says what it leaves out and why, like a short ADR | every weave preset does it |

## 4. 60 skills from the brain library, and where each one is used

All 60 SKILL.md paths were checked and exist (`/home/user/brain/skill-library/<name>/SKILL.md`; on Max's PC it is `C:\brain\skill-library`). None is installed: a preset step or a way above follows the skill's rule.

| skill | its most usable rule | used in |
|---|---|---|
| pruner | Prove each candidate unused, archive shared code first, then require a net-negative diff. | `weave-pruner`, way 6 |
| dead-line-sweep | Delete each standing prompt line in turn and score it; keep safety text unless Max approves. | way 43 |
| code-simplifier | Change only how code works, never what it does; then match project standards. | `weave-pruner`, way 6 |
| clean-code | If a name needs a comment to explain it, rename the name instead. | `weave-pruner`, way 9 |
| naming-analyzer | Flag misleading names first: a name that disagrees with the code's behaviour. | `weave-pruner`, way 9 |
| agent-md-refactor | Find contradictions first, then extract essentials to root and split the rest into linked files. | `weave-map`, way 26 |
| kaizen | Make the smallest viable change, verify it, then start the next; one at a time. | `weave-ralph`, way 1, way 27 |
| scratch-clean | Dry-run first on folders you did not create; refused paths are Max's to delete, never retried another way. | way 42 |
| worktree-cleaner | Ask before every destructive git worktree or branch command; re-check each worktree right before removing it. | way 42 |
| archive-before-delete | Before deleting, confirm each target exists in the archive and matches by sha256, else block it. | `weave-pruner`, way 7 |
| atavism-check | Track a per-line count across first-parent history; a line that hits zero then returns is an atavism. | `weave-pruner`, way 8 |
| brittle-test-audit | Perturb harmlessly (reorder defs, rename locals, set hashseed); a test failing on that is brittle. | `weave-riffle`, way 14 |
| lint-and-validate | Run ruff, bandit and mypy on the changed path after every edit; never report done with failures. | `weave-pruner`, way 10 |
| shellcheck-configuration | Run ShellCheck in CI, and explain every suppressed violation in a comment. | way 10 |
| skill-lint | After editing a skill, check its name matches, its description says when to use it, and named files exist. | way 23, way 35 |
| python-code-style | Let tools settle formatting debates: configure ruff once and enforce it automatically. | `weave-pruner`, way 10 |
| python-type-safety | Annotate every public function, use Protocols for structural interfaces, then enforce with strict mypy or pyright. | way 5 |
| python-error-handling | Validate inputs first, report all validation errors at once, and chain exceptions to keep the trail. | `weave-reflexion`, way 5 |
| silent-failure-hunter | Flag every broad except and fallback that logs but does not surface the error. | `weave-reflexion`, way 5 |
| python-configuration | Fail at boot on missing required config, using typed settings and no hardcoded environment values. | way 29 |
| debugger | Capture the error and stack trace, reproduce, isolate, minimal fix, then verify. | `weave-reflexion` |
| modern-python | Use uv add and uv run, never pip install or manual venv activation. | way 30 |
| context-window-management | Place critical content at the start and end of context, since the middle gets lost. | `weave-map`, way 24 |
| hook-development | Prefer prompt-based hooks for context-aware checks on Stop, SubagentStop, UserPromptSubmit or PreToolUse. | way 28 |
| block-no-verify-hook | Add a PreToolUse Bash hook that blocks --no-verify, --no-gpg-sign and similar bypass flags. | way 39 |
| hook-preflight | Name the interpreter python, never python3, and write matchers as Write/Edit regex. | way 28 |
| hook-unwire | Find hooks by a command substring across all events, dry-run the removal, apply only after checking the list. | way 25 |
| hook-cost-ledger | Price each hook in tokens from real transcripts; mark never-acted-on injected text DROP?. | `weave-map`, way 25 |
| agent-bypass-list | For each agent limit, write the narrowest technically compliant reading and mark which stay open. | way 36, way 39 |
| flaky-test-verdict | Run the test twenty times, count failures as k of n, then vary one factor per round. | `weave-riffle`, way 13 |
| riffle-order | Shuffle test order k times with a seed, run each test alone, and classify STABLE, VICTIM or BRITTLE. | `weave-riffle`, way 12 |
| failing-test-ownership | Before editing, rerun the test alone, check git status, and name the owner: CODE, TEST or ENV. | `weave-reflexion`, way 4 |
| test-fixing | Group failures by error type and file, then fix infrastructure before functionality. | `weave-reflexion`, way 4 |
| triage-dependency-order | Map failing tests to shared helpers, mark dependencies in CLAIMS.json, then fix foundations first. | way 4 |
| tool-design | If a human engineer cannot say which tool to use, the agent cannot; consolidate overlapping tools. | `weave-map`, way 22 |
| test-detect | Detect the framework from config files (first match wins), report it, then run targeted tests. | `weave-riffle`, way 16 |
| bats-testing-patterns | Test each error path with run, asserting a nonzero status and the expected message substring. | `weave-riffle`, way 11 |
| fake-secret-sentinels | Use a long FAKE_KEY_ sentinel, assert it is absent and an expected value is present. | `weave-riffle`, way 15 |
| staged-secret-scan | Scan staged blobs for key shapes; push only on a zero-finding clean result. | way 40 |
| semgrep | Always pass --metrics=off and show the ruleset plan; scans run only after explicit approval. | way 40 |
| sarif-parsing | Parse existing SARIF only; scanning belongs to the Semgrep or CodeQL skills. | way 40 |
| sharp-edges | Judge APIs by the easy path: if misuse is one default away, remove the footgun. | `weave-jury`, way 21 |
| commit-work | Split commits by purpose, stage with git add -p, and check git diff --cached for secrets. | way 38 |
| git-time-order | Prove a plan came first by git history order of the two files, not typed dates. | way 44 |
| create-pr | Before writing the PR, review git log main..HEAD and git diff main...HEAD for full scope. | way 44 |
| code-review-checklist | Check context first: problem, requirements, changed files, and test strategy, before judging code. | `weave-jury`, way 17 |
| check-script-honesty | Read the check script and tests.json, list which tests it runs, and say which were skipped. | `weave-ralph`, way 1 |
| performance-profiling | Measure first, then analyse, then optimise, in that order. | way 31 |
| python-performance-optimization | Profile with cProfile before changing anything, then optimise only the hotspot it reports. | way 32 |
| architecture-decision-records | Write an ADR only for significant choices: context, decision, consequences; skip bug fixes. | way 44 |
| postmortem-writing | Write blameless postmortems: ask what conditions allowed the failure, never who caused it. | `weave-reflexion`, way 3 |
| schema-contract | Declare types, nullability, ranges and unique keys per column, then validate; exit 2 on violations. | way 29 |
| declared-count | Read EXPECTED_<NAME>: n from the header and halt if the parser counts differently. | `weave-ralph`, way 2, way 33 |
| extractor-holdout-score | Lock the pre-registration hash before scoring, and score dev and disjoint holdout sets together. | way 20 |
| experimental-design | Randomize assignment and replicate at the experimental unit, avoiding pseudoreplication. | `weave-jury`, way 18 |
| statistical-claim-multiplicity | Count every test or window tried, reported or not, then apply Benjamini-Hochberg. | `weave-jury`, way 19 |
| prompt-regression-suite | Keep the exam beside the prompt; rerun it on any change and stop on a score drop. | way 34 |
| agent-report-length-check | Check each path exists and each number appears in a tool output; list unverified claims. | way 41 |
| check-under-concurrent-writers | Hold the write claim for a whole long check; a peer's concurrent write is not a code fault. | way 37 |
| memory-prune | Read-only scan of memory: flag index lines to missing files, dangling links, and near-duplicates. | way 43 |

60 of the 60 are placed in a preset or a way. 31 are in preset steps.

## 5. Tuning the presets: what is true on 2026-12-18

- `tuneGHM.py` now learns from bench arms written `<type>@GHM_SEAL_AT=<v>`. Its plan: deep, batch, plan, review and away, each tried at 150000, 250000 and 350000 over 5 rounds on long-cloud-exam with sonnet. That is 75 paid runs.
- The loop (`tune_loop.sh`, rows go to branch `claude/tune-rows-dec14`) has started 4 times since 2026-12-14. It has **0 rows saved**: each time the cloud worker restarted, it killed the round that was running before that round saved. So `tuneGHM.py` still says "not enough data, kept", and no preset limit was changed. Changing one without data would be a guess.
- The same goes for the weave limits: they are starting values copied from the rhythm presets, not measured.
- Fix to try: run the tune loop on Max's PC, or on a machine that does not restart, or cut each round into one run per arm and save after every run.

## 6. Open

1. Bench the 6 weave presets against `race-short`, the current favourite #1 (`FAVOURITES.md`).
2. `presetGHM.py --selftest` should check that pieces come in a working order. Today only `apply` finds a wrong order.
3. Build the ideas marked idea that have a bench payoff: way 12 (riffle exam), 18 (majority tune), 19 (multiplicity tax), 20 (pre-registered tune), 31 (bash-only arm), 37 (sandbox per arm).
