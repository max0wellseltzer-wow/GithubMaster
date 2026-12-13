# 44 tasks that make GithubMaster easier to handle, and 55 ideas behind them

Asked by Max on 2026-12-13: "do the 44 most useful tasks that make githubmaster easier to handle and an objectively more useful and more well thought out tool. Research deeply to inspire both yourself and this work in 55 unique and articulable ways." He chose to plan first: this file is the plan. Pick a batch, and it runs as its own session and PR.

**How this was made.** One read-only agent audited the repo (bench, doctor, lab trials, hooks, settings, git log, sizes). Two agents read outside sources. WebSearch was not available, so they fetched pages with curl through the proxy, and many hosts were blocked. **V** means the agent opened the page and found the claim on it. **U** means unverified: a known primary source that could not be opened. Audit numbers marked *(audit)* come from that agent's commands. They were not re-run for this file, so re-check each one before acting on it.

## Part 1: 55 inspirations

### A. Context and cost (what the model reads)
1. **Smallest high-signal context.** Context is an attention budget: send the fewest tokens that get the outcome. *Anthropic, Effective context engineering for AI agents* (V). → Bench reports each piece's start-context cost, not only pass/fail.
2. **Just-in-time over preloaded.** Keep pointers (paths, queries) and fetch on demand. *Same source* (V). → Start hooks inject pointers, never file bodies.
3. **Three long-horizon tools.** Compaction, notes kept outside the context, and subagents that return condensed results. *Same source* (V). → Bench each separately on long tasks.
4. **Context rot.** Accuracy falls as context grows, and distractors make it worse. *Chroma, Context Rot* (V). → Every always-on line is a quality cost too. Add a "distractor load" bench arm.
5. **Lost in the middle.** Models use the start and end of a context best. *Liu et al. 2023* (V). → Put the critical rules at the edges of injected text.
6. **The cache prefix is fragile.** A change in tools, then system, then messages invalidates everything after it. *Prompt caching docs* (V). → Keep volatile text (counters, dates) out of early injected context.
7. **Cache reads cost about 0.1×.** Cache lifetime is 5 minutes or 1 hour. *Same docs* (V). → A piece that causes cache misses can cost more than it saves. Log cache_read and cache_creation apart.
8. **Clearing old tool results cut 84% of tokens.** Memory plus clearing gave +39%. *Anthropic, Managing context on the Developer Platform* (V). → Baseline for the memory pieces.
9. **Memory as files.** Memory is a directory the agent reads and writes. *Memory tool docs* (V). → Keep memory diffable and inspectable.
10. **Initializer plus progress log.** For multi-session work, write `init.sh` and a progress file, and make one increment per session. *Anthropic, Effective harnesses for long-running agents* (V). → A preset can create both.
11. **JSON for what must not be rewritten.** Models edit JSON checklists less wrongly than Markdown. *Same source* (V). → Store rails and checklists as JSON.
12. **End-to-end proof before "done".** Agents claimed features worked that did not. *Same source* (V). → Checks demand command output, not a claim.
13. **Simplest thing that works.** Add agentic complexity only when it measurably helps. *Anthropic, Building effective agents* (V). → Every piece earns its place by a bench delta.
14. **Design the agent-computer interface.** Hook and refusal texts are a UI. *Same source* (V). → Short messages that are actionable and name the next step.
15. **Token-efficient tools.** Namespace tools, offer concise and detailed modes, and truncate with a message. *Anthropic, Writing effective tools for agents* (V). → `--budget` and concise modes for fractal and graphify.
16. **Held-out evals.** Generate tasks, read transcripts, revise, then check on tasks held back. *Same source* (V). → A bench split that pieces are never tuned on.
17. **Progressive disclosure for skills.** Only the name and description load at start. *Anthropic, Agent Skills* (V). → Keep big skill bodies on demand only.
18. **Short subagent descriptions.** Put the detail in the system prompt. *Claude Code subagents docs* (V). → Lint the total size of all descriptions.
19. **Imports don't save.** @imports load with their parent, and auto memory loads at most 200 lines or 25 KB. *Claude Code memory docs* (V). → Never count imports as savings.
20. **See the context.** `/context` shows what fills it. MCP tool definitions are deferred, and simple subagents can run on Haiku. *Claude Code costs docs* (V). → Snapshot `/context` per preset.
21. **Two failed corrections, then /clear.** *Claude Code best practices* (V). → A rerun-budget metric and a nudge.
22. **Re-inject after compaction.** A SessionStart hook with the `compact` matcher can restore state. Exit codes mean different things per event. *Hooks guide* (V). → Test each guard's exit-code behaviour per event.
23. **Code over streaming.** Tool search cut 85% of definition tokens, and code execution cut 150k tokens to 2k. *Anthropic, Advanced tool use; Code execution with MCP* (V). → Scripts filter results before Claude reads them. This is the heavy brace.
24. **Examples in tool descriptions** raised accuracy from 72% to 90%. *Same source* (V). → One example call per tool or skill.
25. **Token use explains about 80% of performance variance** in multi-agent research. *Anthropic, Multi-agent research system* (V). → Always report cost next to any quality gain.

### B. Measuring honestly
26. **Paired differences with error bars.** Use clustered standard errors and power analysis. *Anthropic, A statistical approach to model evals; Miller 2024* (V). → With and without a piece, on the same task, with a confidence interval.
27. **pass^k.** Reliability is the chance that all k tries succeed, and it falls fast. *τ-bench* (V). → Reliability is what cuts reruns.
28. **Benchmarks hide errors.** 32.67% of SWE-bench "passes" had the answer leaked in the issue, and 31.08% passed on weak tests. *SWE-Bench+* (V). → Audit bench tasks for answer leakage through memory or the graph.
29. **Human-checked subsets.** Remove underspecified tasks and unfair tests. *SWE-bench Verified* (U). → Check each bench task's spec before trusting it.
30. **Start from 20–50 real failures, and isolate trials.** A task at 0% on pass@100 is a broken task. *Anthropic, Demystifying evals for AI agents* (V). → Seed the bench from the error atlas.
31. **Judge bias.** LLM judges show position, verbosity and self-preference bias. Give them a rubric and an "Unknown" option. *Zheng et al. 2023* (V). → If the bench uses a model grader, swap the order of the two runs.
32. **Goodhart's law.** A measure that becomes a target stops measuring. *Wikipedia* (V). → Rotate the probes and keep some held out.
33. **SLOs make "good enough" explicit.** *Wikipedia, Service-level objective* (V). → A start-context SLO that fails the gate.
34. **Delete alerts nobody acts on.** *DORA, Monitoring and observability* (V). → Count how often each hook fires against how often it is acted on.
35. **Throughput and instability, including rework rate.** *DORA metrics* (V). → Track PR-to-merge time and follow-up fixes.
36. **Golden signals on one page:** latency, traffic, errors, saturation. *Google SRE book* (U). → One status view of hook latency, fires, failures and context budget.

### C. Shape of the tool
37. **Do one thing well.** Output becomes input. *Unix philosophy* (V). → Merge overlapping pieces. Don't grow flags.
38. **Gall's law.** Working complex systems grow from working simple ones. *Wikipedia* (V). → Grow presets one proven piece at a time.
39. **Second-system effect.** *Wikipedia* (V). → A "v2" must replace and delete its v1 in the same change.
40. **Hyrum's law.** Every observable behaviour gets depended on. *Wikipedia, API* (V). → Run `graphify affected` before changing any output format.
41. **Conway's law.** Design copies the communication structure. *Wikipedia* (V). → Uncoordinated sessions breed duplicate pieces. Give lanes owners.
42. **Toggle debt.** A switch that every preset turns on is dead weight: remove it and its dead branches. *Wikipedia, Feature toggle* (V). → Prune preset options that are always on.
43. **Cognitive load.** Cut extraneous load. *Wikipedia; Team Topologies* (V/U). → Every injected line earns its tokens.
44. **Strangler fig.** Replace gradually behind a stable interface. *Wikipedia* (V). → Retire a piece by routing callers through its replacement, then delete it. Don't just archive it.
45. **Fitness functions.** Automated tests of structural properties. *ThoughtWorks* (U). → Gate checks for no dead refs, no imports from the archive, and a cap on README size.
46. **Chesterton's fence.** Know why it was built before removing it. *Chesterton 1929* (U). → Every deletion records why the piece existed.
47. **Deprecation needs an owner, a migration path and enforcement.** *Software Engineering at Google, ch. 15* (U). → Archived folders get an owner, a replacement and a delete date.
48. **ADRs.** Short, numbered, immutable decision records. *Nygard 2011* (U). → New sessions read why, instead of re-arguing it.
49. **README-driven development.** *Preston-Werner 2010* (U). → A new piece starts as a 10-line README that names one thing and its bench test.
50. **Diátaxis.** Tutorials, how-tos, reference and explanation are kept apart. *diataxis.fr* (U). → Research notes stay out of the how-tos.
51. **Human-first CLIs.** Running with no arguments prints usage and the next command, and errors say the fix. *clig.dev* (U). → Apply this to every `*GHM.py` and `install.py`.
52. **Doctor commands with fix lines.** *brew doctor, flutter doctor* (U). → One front door that prints a fix for each fault.

### D. Many sessions on one repo
53. **Trunk-based, at most 3 live branches, merged daily.** *DORA* (V). → Cap concurrent session branches.
54. **Small batches.** Easier to review, merge and roll back, and they offset the instability AI adds. *DORA* (V). → One piece or one fix per PR. This is the cure for merge churn.
55. **Merge queue and owners.** Test each PR against main plus the PRs queued ahead of it, and name an owner per folder. *GitHub merge queue docs* (U); *DORA code maintainability* (V). → Parallel sessions can't break master together.

## Part 2: 44 tasks

Sizes: **S** fits in under one session, **M** takes about one session, **L** takes more. Batches are in the suggested order. Within a batch, run the tasks top to bottom. "Idea" points at Part 1.

### Batch 1: Turn the health checks green (cheap, unblocks everything)
| # | Task | Done when | Size | Idea |
|---|---|---|---|---|
| 1 | Fix the 8 dead script references in SKILL.md files *(audit: e.g. shutdown-ritual SKILL.md:27, memory-links SKILL.md:16/19, mutation-plants SKILL.md:17)* | docs probe over `loadout/**/*.md` and `workshop/lab/**/*.md` prints `0 problems`; the lab reads 15 of 15 | S | 45 |
| 2 | Keep `__pycache__` out: gitignore it, and have checkup and doctor skip cache folders | `python workshop/bench/checkupGHM.py` exits 0 *(audit: 4 faults, all pycache)* | S | 34 |
| 3 | Reconcile the cloud setup receipt (`cloudGHM.py`) with `.claude/preset.txt`: the setup applied sure-quality, preset.txt names frugal *(audit: doctor's `cloud` row)* | doctor shows no `cloud` fault | S | 33 |
| 4 | Hooks fall back to the current folder when `CLAUDE_PROJECT_DIR` is unset, or say so loudly *(audit: all 13 printed 0 B without it)* | a SessionStart hook run without the variable prints its normal output | S | 14 |
| 5 | Network-dependent checks report SKIPPED (offline) instead of failing *(audit: 20 proxy 403s)* | bench and doctor run in a no-network sandbox with 0 network faults | S | 34 |
| 6 | Fix references to a top-level `archived/` that does not exist *(audit)* | `grep -rn "[^/]archived/"` in live docs and tools finds none that are wrong | S | 45 |

### Batch 2: Cut what every session pays at start
| # | Task | Done when | Size | Idea |
|---|---|---|---|---|
| 7 | Measure, then cap SessionStart injection at a budget; trim the fractal (1,991 B) and readyGHM (1,843 B) outputs *(audit: 6,267 B from 13 hooks)* | the measured total is ≤ 4,000 B, and a paired bench run shows no drop in right answers | M | 1, 43 |
| 8 | Remove the SessionStart hooks that never print, or prove each one prints when needed *(audit: 5 printed 0 B)* | the hook count falls, or each remaining one has a test showing when it prints | S | 34 |
| 9 | Merge `graph_fresh` and `graph_map` into one hook, keeping the callers that load graph_fresh by path working (`loadout/skills/health/graph-freshness/graph_status.py:25`, `loadout/doctorGHM.py:167`) | one graph hook; same output; graph_status and doctor still pass | S | 37, 40 |
| 10 | Move volatile text (the "RTK saved N tokens" counter, dates) out of early context, or make it stable | two consecutive SessionStart runs print identical bytes | S | 6, 7 |
| 11 | Extend the existing `benchGHM.py --startgate` (start bytes against each preset's `start_bytes`) to count skill and agent descriptions too, and run it in the gate | the gate fails when a hook or a description pushes the total over budget | S | 33, 18 |
| 12 | Check that the post-compaction state re-injection exists and works (SessionStart `compact` matcher) | a compaction in a test session shows the state packet afterwards | S | 22, 3 |
| 13 | Generate the 182 `permissions.deny` entries from one list with globs, instead of Edit/Write pairs per file | settings.json is built from the list; the deny behaviour is identical (test the old list against the new) | M | 37 |

### Batch 3: Measure honestly (the 10 quality measures)
| # | Task | Done when | Size | Idea |
|---|---|---|---|---|
| 14 | Add 10 quality measures as bench columns: (1) right answer, (2) tokens per task, (3) start weight in bytes, (4) steps (turns and tool calls), (5) rework (a command rerun, or an edit undone), (6) backed claims (share of final-answer claims that cite a file:line or a command run), (7) asks covered (each asked item done or flagged), (8) stiffness (task 28), (9) brace aim (share of injected braces the session used), (10) recovery (steps to get back on track after a compaction) | a bench run prints all 10 for each arm | L | 26, 27, 32 |
| 15 | Record cache_read and cache_creation tokens apart in every bench row | the bench sheet has both columns, filled | M | 7 |
| 16 | Report pass^k beside pass@1 (k = 3 by default) | the bench report shows pass^3 | M | 27 |
| 17 | Make the existing `--paired`, `--odds` and `--power` (`workshop/bench/benchGHM.py`) part of the default report | each arm comparison prints a delta ± CI and the runs needed | M | 26 |
| 18 | Keep a held-out task split that pieces are never tuned on | the split is fixed in a file, and the report shows tuned and held-out results apart | M | 16, 32 |
| 19 | Read `workshop/bench/atlasGHM.py` first; if it doesn't already, have the error atlas count hits per signature *(audit: `.claude/error-atlas.jsonl` has 12 rows, one per event)* | the atlas reports the top signatures with counts | S | 30 |
| 20 | Seed 20 bench tasks from real logged failures (atlas, lab, the dead-path bug in PR 262) | 20 tasks exist, each linked to its failure | M | 30 |
| 21 | Audit bench tasks for answer leakage through memory, the graph or notes | each task is marked clean, or fixed | M | 28 |
| 22 | Log each hook fire (no such log exists yet), and count it as acted on when the session's next tool call or reply does what the hook named; list prune candidates | a report per hook from the log; candidates go to the owner, nothing is deleted automatically | M | 34, 46 |

### Batch 4: The neural-lace-brace
| # | Task | Done when | Size | Idea |
|---|---|---|---|---|
| 23 | Bring the `.brace` format (`workshop/archived/brain/fractal-memory/fz.py`, `braces/`) into a live loadout piece with three weight classes: light rails of about 100 B, medium cards of about 600 B, and heavy scripts | the piece installs; `brace "<task>"` picks the right class; selftest passes | M | 23, 11 |
| 24 | First arms: inject the best brace on UserPromptSubmit and SubagentStart, and only when it matches | a prompt about a bug gets the fix-bug rail; an unrelated prompt gets nothing | M | 2, 17 |
| 25 | Hand-write the first light rails from this session's evidence: archived paths, `git add -A` is denied (stage by name), no edits in the main folder (use a worktree), keep commit messages and gate output in `scratch/`, a merge conflict in a generated file means taking master's version | 5 or more rails, each with a test prompt that triggers it | S | 10, 30 |
| 26 | More arms: after compaction, before matching tool calls, at the Stop check, and in helper prompts | each arm has a trigger test | M | 3, 22 |
| 27 | Heavy braces: scripts that do the work, so Claude reads only the result (e.g. sync a worktree with master and resolve conflicts in generated files; run the gate and print only the failures) | 2 scripts, each replacing a sequence of steps seen in transcripts | M | 23 |
| 28 | Stiffness measure: log each block or force by a brace or guard. A block counts as wrong when the task's correct solution needed the blocked action (judged against the bench task's known answer) | a false-block rate appears in the bench | M | 14, 34 |
| 29 | Run the neural-lace workflow from a session that can run saved workflows, to get the first lace map *(item 1; owner action)* | a lace map exists with measured or ESTIMATE-labelled savings | M | 13, 26 |

### Batch 5: Many sessions, one repo
| # | Task | Done when | Size | Idea |
|---|---|---|---|---|
| 30 | A worktree helper, after reading what `loadout/checks/gate` and `rebuild.island/island_check.py` already do: one command that creates a worktree and branch from master, moves a session's edits from the main folder, and keeps the commit message in `scratch/` | one command does it, with a selftest covering edits made in the main folder | S | 14, 54 |
| 31 | Cut merge noise: sync by merging master only when there is a conflict, and land one piece per PR *(audit: 156 of the last 300 commits are merges)* | the share of merge commits in the next 100 commits falls | M | 53, 54 |
| 32 | Turn on a merge queue or auto-merge for PRs that pass the gate *(owner setting)* | no two green PRs break master together | M | 55 |
| 33 | Owners per kit group (an OWNERS line naming the lane or preset) | every `loadout/kits/*` group has an owner | S | 41, 55 |
| 34 | A progress-file convention for multi-session tasks: an init step plus `progress.json` | a preset creates it; the state packet reads it back | M | 10, 11 |

### Batch 6: Hygiene and size
| # | Task | Done when | Size | Idea |
|---|---|---|---|---|
| 35 | Archive policy: each folder under `workshop/archived` gets an owner, a replacement and a delete date, and the gate warns on new live references into the archive | a gate check exists; it would have caught the `../brain` bug | S | 45, 47 |
| 36 | One source for each installed copy (fractal.py and the others): generate the copies, and check them for drift *(audit: "sync installed fractal.py" commits)* | a drift check in the gate; no hand-sync commits | M | 37, 44 |
| 37 | Fold the four hook sidecars (`.correct`, `.harm`, `.useful`) into one JSON per hook *(audit: 130 sidecars)* | one file per hook; the readers are updated | M | 11, 37 |
| 38 | Move generated bulk out of workshop/ (180 MB *(audit)*), to gitignored or regenerable output, after checking who reads it | the repo shrinks; `graphify affected` on each moved path lists no live reader, and the gate passes | L | 46 |

### Batch 7: Easier to understand and drive
| # | Task | Done when | Size | Idea |
|---|---|---|---|---|
| 39 | README opens with one paragraph on what it is and 3 commands; install routes and the command table move lower | the first command appears within README's first 20 lines (`head -20 README.md`) | S | 17, 49 |
| 40 | Unify the three existing health tools (`loadout/doctorGHM.py`, `workshop/bench/checkupGHM.py`, `loadout/somnologistGHM.py`) and the lab behind one front door, with one fix line per fault | one command, and each fault has a fix line | M | 52 |
| 41 | CLI pass: running any `*GHM.py` or `install.py` with no arguments prints usage and the next step; errors print the fix | a selftest runs every script with no arguments | M | 51 |
| 42 | A `decisions/` folder of ADRs, seeded from `workshop/archived/brain/brain/_decisions.md` and `loadout/kits/remember/compact/compact.rejected/rejected.py` entries | the top 10 decisions are written down; the session-start map points there | M | 48, 46 |
| 43 | One example call and a size check for each tool, skill and subagent description | a lint reports sizes; each description has an example | M | 24, 18 |
| 44 | Split the top-level docs into tutorial, how-to, reference and explanation | a docs index lists the four; research stays out of how-tos | L | 50 |

## What I'd run first
Batch 1 (all S) turns bench, doctor and lab green, so every later change is measured against a clean baseline. Then batch 3's task 14, because the 10 measures are how we will know whether anything else helped. Batch 4 (the brace) follows once there is something to measure it with.
