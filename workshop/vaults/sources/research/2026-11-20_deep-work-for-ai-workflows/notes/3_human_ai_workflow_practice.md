# Human side of AI-agent work: focus, waste, and efficient Claude Code practice

Notes compiled 2026-11-20. Tags: [V] = verified on the primary page, read in full this session. [S] = secondary source or search snippet only. UNVERIFIED = claim seen but not traceable to a primary page.

Access limit (important for the writer): this session's network allowed full-page fetches only from code.claude.com. Fetches of metr.org, arxiv.org, simonwillison.net and blog.robbowley.net failed (host not in the allowed list). So every claim about METR, Willison, Osmani, Ronacher, Stack Overflow, DORA and Anthropic's internal study below is [S] from search results, not from a full read. The Claude Code practice claims are [V].

## Sources read in full, with Newport mapping

### Takeaway
Four primary Claude Code documentation pages were read in full (costs, best practices, context window, and part of model config). They are current as of 2026-11-20 and reference Claude Code versions up to v2.1.305. The human-side essays could not be fetched and are covered from snippets only.

### Cited Findings
**1. "Manage costs effectively" (Claude Code docs).** URL https://code.claude.com/docs/en/costs. Author: Anthropic (no byline). Date: no page date; it references v2.1.305, so it is current Nov 2026. Read in full [V].
- Enterprise average is about $13 per developer per active day and $150-250 per developer per month. 90% of users stay below $30 per active day [V].
- `/clear` costs nothing. `/compact` "reads the conversation it summarizes," so compacting a large context is itself a large request [V].
- Long-session cost drivers: the full history is resent on every request and on every tool-result turn. Cache misses after a break. Scheduled `/loop` tasks, cross-session messages, goal check-ins (capped at 3 idle check-ins per goal since v2.1.246), subagents, and teammates all keep spending while you are idle [V].
- Agent teams use about 7x more tokens than a standard session when teammates run in plan mode [V].
- Hooks can preprocess output, for example grepping a 10,000-line log down to its ERROR lines ("tens of thousands of tokens to hundreds"), or a PreToolUse hook that tails test output to 100 lines. Also: keep CLAUDE.md under 200 lines and move workflow-specific instructions into skills [V].
- Newport links: *drain the shallows* (cut standing overhead such as idle loops, background check-ins and unused MCP servers). *Shutdown ritual* (clear or compact before stepping away; `/usage` even recommends "Compact before you step away · run /compact"). *Any-benefit mindset* (an MCP server or teammate needs to earn its cost; `/usage` attributes usage per server or subagent).

**2. "Best practices for Claude Code" (Claude Code docs).** URL https://code.claude.com/docs/en/best-practices. Author: Anthropic. Date: undated, current Nov 2026. Read in full [V].
- "Watch the first minute, press `Esc` the moment Claude drifts, and after two failed corrections run `/clear` and write a better prompt instead of a third" [V].
- Spec-first: "Interview me until you could write the spec, then write it to SPEC.md". Then "start a fresh session to build from it, so the build begins with a clean context and a written definition of done" [V].
- "Give Claude something it can run that comes back pass or fail. Once it has that, it can keep going on its own and you don't have to watch." Without it, "you [are] the test suite" [V].
- Five questions before an unattended run: (1) what does done look like, (2) can it check its own work, (3) what may it touch, (4) what stops it (`--max-turns`, `--max-budget-usd`, a spend limit), (5) where does the result go and who signs off [V].
- A "What you can stop doing" table retires older advice: treating context as the main constraint (1M windows plus auto-compaction now), ALL CAPS emphasis, using subagents to protect context, "think hard" prompt keywords (effort is now the control; `ultrathink` still works for one turn), and "loop until done" exhortations [V].
- Newport links: *time-blocking and deep-work rituals* (set up a self-checking run, then leave it alone instead of babysitting). *Attention residue* (the first-minute check plus fresh sessions; a clean session per task is the agent analogue of single-tasking). *Shutdown ritual* (the five pre-flight questions before leaving a run unattended; `/rename` plus `--resume` for multi-day work).

**3. "Explore the context window" (Claude Code docs).** URL https://code.claude.com/docs/en/context-window. Author: Anthropic. Date: undated, current. Read in full [V].
- Illustrative startup load before you type: system prompt 4,200 tokens, auto memory 680, environment 280, MCP tool names 120, skill descriptions 450, user CLAUDE.md 320, project CLAUDE.md 1,800. Each file read costs about 1,100-2,400 tokens, and `npm test` output about 1,200. The example session reaches 22,225 tokens before `/compact` and 17,095 after. Its subagent spent 9,890 tokens in its own window and returned a 420-token summary [V].
- After compaction Claude Code re-reads up to 5 recent files (a file over 5,000 tokens comes back as a reference only). Skill bodies are re-injected, capped at 5,000 tokens per skill and 25,000 total. The plan-mode plan is re-injected from disk [V].
- `/autocompact 500k` sets how full the window gets before auto-compaction. `/compact focus on X` before a new long task. `/rewind` then "Summarize from here" compacts part of the conversation [V].
- Newport links: *attention residue* (stale context is the model's residue; clear between tasks). *Rituals* (the plan file persists across compaction, so it works as the anchor document).

**4. "Model configuration" (Claude Code docs), first 100k of 134k characters read.** URL https://code.claude.com/docs/en/model-config. Author: Anthropic. Date: undated, current [V, partial].
- Effort levels are `low`, `medium`, `high`, `xhigh` and `max`. Opus 5.5, Sonnet 5.5, Haiku 5.5 and Fable 5.2 default to `medium`. Opus 4.7 defaults to `xhigh`. Other listed models default to `high` [V].
- Intended uses: `low` for "quick exchanges where you review each result" (brainstorming, renames). `medium` for scoped feature work. `high` for bug fixes in existing code. `max` for hard unattended problems, though it "may show diminishing returns and is prone to overthinking" [V].
- `opusplan` uses Opus in plan mode and switches to Sonnet for execution. The `haiku` alias is the "fast and efficient Haiku model for simple tasks." On the Anthropic API there is no long-context premium beyond 200K tokens, except Haiku 5.5 on prompts over 100K [V].
- Newport links: *any-benefit mindset* (match effort and model to the task instead of always using the maximum). *Embrace boredom* (`low` effort plus fast back-and-forth suits shallow tasks, so save `high` or `max` for runs you block time for).

**Not read in full (fetch blocked), snippets only:** METR blog and paper (July 2025), METR uplift update (2026-02-24), Simon Willison "Embracing the parallel coding agent lifestyle" (2025-10-05), Addy Osmani "Your parallel Agent limit" (2026-04-07), Anthropic "How AI is transforming work at Anthropic" (Dec 2025), Stack Overflow 2025 survey, DORA 2025. See the sections below [S].

### Inferences
- Read together, the docs describe a human ritual: spec interview, fresh session, verification target, unattended run with caps, review of evidence, then `/clear`. This maps closely onto Newport's plan-the-block, deep-block, shutdown sequence.

### Gaps
- No full read of any human-focused essay (Willison, Osmani, Ronacher, Hashimoto, Yegge) because the network allowlist blocked those hosts. The writer should treat those claims as [S].
- The older Anthropic engineering post "Claude Code: Best practices for agentic coding" (anthropic.com, April 2025) was not fetched. Its "explore, plan, code, commit" and "think / think hard / ultrathink" keyword advice is partly superseded by the current docs page (see the "What you can stop doing" table above) [V for the supersession].

## METR RCT (July 2025) and its 2026 follow-up

### Takeaway
In early-2025 conditions, experienced developers on their own mature repositories were about 19% slower with AI while believing they were about 20% faster. METR's February 2026 update says that finding is "now outdated" and speedups "seem likely." But METR could not measure the new effect reliably, partly because developers now run parallel agents and refuse to work without AI.

### Cited Findings
- Design: a randomized controlled trial with 16 experienced open-source developers and 246 real issues on large, mature repositories they knew well. AI tools (mainly Cursor Pro with Claude 3.5/3.7 Sonnet, which is UNVERIFIED in this session) were used Feb-Jun 2025. Result: tasks took 19% longer with AI, CI roughly +2% to +39% [S] — [ScienceBlog summary](https://scienceblog.com/t-a-randomized-trial-by-metr-found-that-experienced-developers-completed-real-coding-tasks-19-slower-when-allowed-to-use-ai-tools-yet-afterwards-they-estimated-on-average-that-ai-had-made-them-20-fast/); [particula.tech](https://particula.tech/blog/ai-coding-tools-developer-productivity-paradox); primary: [METR paper PDF](https://metr.org/Early_2025_AI_Experienced_OS_Devs_Study-paper.pdf) (not fetched).
- Perception gap: developers forecast a 24% speedup beforehand and still believed in a 20% speedup afterwards, while measured 19% slower [S] — [particula.tech](https://particula.tech/blog/ai-coding-tools-developer-productivity-paradox).
- Time allocation: METR hand-labeled 143 hours of screen recordings at about 10-second resolution. With AI, developers spent less time actively coding and searching, and more time prompting, waiting on generations, reviewing AI output, and idle (no activity at all). One write-up gives about 4% of AI-allowed time waiting on generations and about 9% reviewing and cleaning AI output. No idle percentage was found [S] — [Sean Goedecke](https://www.seangoedecke.com/impact-of-ai-study/); [the-decoder](https://the-decoder.com/ai-coding-can-make-developers-slower-even-if-they-feel-faster/); [danilchenko.dev](https://www.danilchenko.dev/posts/ai-coding-productivity-paradox/).
- Contributing factors: developers accepted under 44% of generations; slowdown was larger where developers had deep repository familiarity; AI performed worse in large, complex repositories (paper section C.1.3); and developers reported over-optimism. The authors say the factors are setting-specific and do not imply AI is not useful elsewhere [S] — [getdx.com](https://getdx.com/blog/metr-study-on-how-ai-affects-developer-productivity/); [i-programmer](https://www.i-programmer.info/news/99-professional/18179-ai-leads-to-slowdown-in-developer-productivity.html).
- 2026 follow-up, METR post "We are Changing our Developer Productivity Experiment Design," dated 2026-02-24. METR on X: "Previously, we found a 20% slowdown. That finding is now outdated. Speedups now seem likely, but changes in developer behavior make our new results unreliable" [S] — [METR post](https://metr.org/blog/2026-02-24-uplift-update/) (not fetched); [METR on X](https://x.com/METR_Evals/status/2026355544668385373).
- Why the follow-up was unreliable: pay was cut from $150/hr to $50/hr, which caused selection effects. Developers avoided tasks they did not want to do without AI, and 30-50% of invited developers reportedly declined for that reason. Time tracking was unreliable for some developers, and the design struggles when participants "use agents to parallelize over multiple tasks." METR is considering developer-level randomization [S] — [search summary of METR post](https://metr.org/blog/2026-02-24-uplift-update/); [Rob Bowley, 2026-04-04](https://blog.robbowley.net/2026/04/04/metrs-developer-productivity-research-2026-update/).
- Follow-up numbers: 57 developers, more than 800 tasks, 143 repositories. Estimates were -18% time for returning developers and -4% for new developers (i.e., speedups), but the CIs cross zero. Some blogs misreport this as "18% faster, reversed." Bowley and particula say it is not a reversal [S, numbers UNVERIFIED on primary] — [particula.tech](https://particula.tech/blog/metr-reversed-19-percent-slower-ai-coding-study); [Rob Bowley](https://blog.robbowley.net/2026/04/04/metrs-developer-productivity-research-2026-update/).
- METR May 2026 survey of 349 technical workers: median self-estimate of a 2x increase in the value of their work from AI. This is self-report, not measurement [S, UNVERIFIED on primary] — [search summary citing Rob Bowley](https://blog.robbowley.net/2026/04/04/metrs-developer-productivity-research-2026-update/).
- Related evidence on perception and trust. Stack Overflow 2025: 84% use or plan to use AI; only about 29-33% trust its accuracy (figures vary by outlet); 46% distrust it; 66% cite "almost right, but not quite" as the top frustration; 45% say debugging AI code takes longer than expected [S] — [VentureBeat](https://venturebeat.com/technology/stack-overflow-data-reveals-the-hidden-productivity-tax-of-almost-right-ai-code); [Stack Overflow blog](https://stackoverflow.blog/2025/10/23/what-leaders-need-to-know-from-the-2025-stack-overflow-developer-survey/).
- DORA 2025, reported secondhand: AI correlates positively with throughput and negatively with delivery stability; about 90% use AI at work [S, UNVERIFIED on primary] — [Unblocked blog](https://getunblocked.com/blog/dora-metrics-ai-era/).
- Anthropic internal study (Aug 2025 data, published Dec 2025): 132 engineers surveyed, 53 interviews, 200K Claude Code sessions. More than half said they can "fully delegate" only 0-20% of their work. Average consecutive autonomous tool calls rose from about 10 to 21. About 27% of Claude-assisted work would not have been done otherwise. Some interviewees reported skill-erosion worries [S] — [Anthropic research page](https://anthropic.com/research/how-ai-is-transforming-work-at-anthropic) (not fetched); [interviewquery](https://www.interviewquery.com/p/anthropic-ai-skill-erosion-report).

### Inferences
- The METR gap between felt and measured speed is the key human-side lesson. Waiting and idle gaps feel effortless and so feel fast, but they fragment the block. Newport's *attention residue* and *embrace boredom* both apply: short waits invite phone or tab switching that leaves residue.
- The 2026 update's failure modes (parallel agents, refusal to work without AI) show behavior has moved to multi-agent supervision. That makes parallel-attention cost the 2026 question, not single-assistant speed.

### Gaps
- Exact idle-time percentage, and the full five-factor list from the METR paper: not obtained (metr.org and arxiv.org were blocked).
- Exact numbers and CIs from the 2026-02-24 METR post, and whether METR published a redesigned study between March and November 2026: not verified.

## Babysitting, waiting, parallel agents, and attention residue

### Takeaway
Practitioner consensus in 2025-2026 is that human review and attention, not agent throughput, is the bottleneck. Running several agents costs mental-model reload on every switch, plus ambient "background vigilance." Reported practical ceilings are about 3-4 parallel threads (secondhand). The docs' answer is to make runs self-verifying and capped, so the human checks in at boundaries instead of watching.

### Cited Findings
- Simon Willison, "Embracing the parallel coding agent lifestyle" (2025-10-05): runs several agents, often in separate worktrees, but can review and land only one significant change at a time. Review is the bottleneck. He picks parallel tasks that do not overload attention (research, proofs of concept, small maintenance) [S] — [search summary](https://simonwillison.net/2025/Oct/5/parallel-coding-agents/) (not fetched); [Pragmatic Engineer](https://blog.pragmaticengineer.com/new-trend-programming-by-kicking-off-parallel-ai-agents/).
- Addy Osmani, "Your parallel Agent limit" (2026-04-07): human attention does not scale with agent count; supervision and integration stay a single stream. Each switch means rebuilding the mental model (what the task was, what approach the agent took, which earlier decisions constrain it), and the recovery cost is what adds up. Unwatched agents cause steady background anxiety ("background vigilance"). He advises tracking review quality, not agent count [S] — [addyosmani.com](https://addyosmani.com/blog/cognitive-parallel-agents/) (not fetched); [Josh Tuddenham](https://joshtuddenham.dev/blog/stop-multitasking/).
- Osmani's reported personal ceiling is about 3-4 threads, and he relays Willison being "wiped out" by late morning after running 4 parallel agents [S, secondhand, UNVERIFIED on primary] — [zapara PR #50](https://github.com/drakulavich/zapara/pull/50); [digital opua](https://digital-opua.ch/en/blog/agent-orchestration-patterns).
- Armin Ronacher (Pragmatic Engineer interview): he still sometimes kicks off parallel agents, "but not as much as he used to" [S] — [Pragmatic Engineer](https://blog.pragmaticengineer.com/new-trend-programming-by-kicking-off-parallel-ai-agents/).
- "You can parallelize the work faster than you can parallelize your attention." Treat each parallel effort as a labeled thread with its own branch and scope [S] — [Codacy](https://blog.codacy.com/does-your-engineering-team-have-a-parallelization-strategy-for-ai-coding-agents-2026).
- The docs' version of this: subagents "run in the background by default." A fresh subagent "first has to gather context your conversation already had, so it can end up slower," and delegating does not give a smarter answer, only parallelism or fresh eyes [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- Parallel mechanics: `claude -w feature-auth` starts a session in a new worktree. `.worktreeinclude` copies gitignored files. `/batch <change>` splits mechanical work into 5-30 units, each with its own worktree and PR. `claude agents` (research preview) gives one screen for all background work. A second session works as an independent reviewer [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- Removing babysitting overhead: interactive sessions start in auto mode, where a classifier approves routine actions. `/fewer-permission-prompts` builds an allowlist from transcripts. `/insights` estimates how many permission prompts auto mode could have handled [V] — [best practices](https://code.claude.com/docs/en/best-practices); [costs](https://code.claude.com/docs/en/costs).
- Hashimoto and Yegge: no source found in this session.

### Inferences
- Newport mapping. *Attention residue*: every agent switch is a task switch, and the residue (Osmani's "reload") is the cost. *Batching*: review agent outputs in scheduled review blocks instead of on every notification. *Time-blocking*: give each block one primary agent thread plus at most 1-2 low-attention background tasks. *Drain the shallows*: cut permission-prompt interruptions with auto mode or allowlists. *Embrace boredom*: do not fill generation waits with feeds.
- The docs' "give it a pass/fail check" and "watch the first minute" amount to front-loading attention, then disengaging. That is the opposite of continuous babysitting.

### Gaps
- No controlled study found that measures the attention cost of N parallel agents. The evidence is practitioner essays only.
- Mitchell Hashimoto and Steve Yegge material not located.

## Claude Code practices that save tokens and attention (current docs)

### Takeaway
The current docs (Nov 2026) say: `/clear` between unrelated tasks (free), focused `/compact` only when you need continuity, plan mode or a spec before complex work, a verification target, a short CLAUDE.md (under 200 lines, only what the repo cannot show), skills for workflow-specific procedures, hooks for deterministic rules and output trimming, Haiku or Sonnet for simple or subagent work, effort matched to the task, CLI tools over MCP, and `/usage` plus `/context` to see where tokens go.

### Cited Findings
- Context: "a session that's collected three unrelated tasks re-reads all three on every turn of the fourth." The cache discount applies only while the cache is warm [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- Prompt cache lifetime is about 1 hour on a subscription and 5 minutes on an API key, cloud provider or usage credits. Subagents get 5 minutes. On the 1-hour cache, a session past about 200K tokens that sits idle is compacted shortly before the cache expires ("after lunch you continue from a summary"). "If you don't need the history at all, a fresh session still costs less" [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- `/clear oauth-migration` names the session you leave. `/rename` plus `claude --resume <name>` resumes later, checkpoints included. `/btw` asks a side question without adding to history [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- Plan mode: Shift+Tab before implementation, "preventing expensive re-work when the initial direction is wrong." Course-correct with Esc; `/rewind` or Esc twice restores code and conversation. Write specific prompts: "improve this codebase" triggers broad scanning [V] — [costs](https://code.claude.com/docs/en/costs).
- CLAUDE.md should hold only: exact test, typecheck and lint commands; places where the code misleads; decisions not in the repo; "anything you've had to correct twice already." Do not describe the architecture, because "Claude reads the repo itself." `/context all` confirms what loaded [V] — [best practices](https://code.claude.com/docs/en/best-practices). Keep it under 200 lines [V] — [costs](https://code.claude.com/docs/en/costs).
- Deterministic vs non-deterministic: "If you keep adding emphasis to a CLAUDE.md line and Claude still misses it, that's a sign the line belongs in a hook." A Stop hook that exits 2 sends Claude back to work until the check passes [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- MCP: tool definitions are deferred by default (only names and instructions enter context). Prefer CLI tools such as `gh`, `aws`, `gcloud` and `sentry-cli`, and disable unused servers via `/mcp`. Code-intelligence (LSP) plugins replace grep-then-read-many-files patterns [V] — [costs](https://code.claude.com/docs/en/costs).
- Model and effort: the default is Opus 5.5 at medium effort. "Sonnet costs less on routine work." Use `model: haiku` for simple subagents and give review subagents `tools: Read, Grep, Glob` only. Thinking tokens are billed as output. `MAX_THINKING_TOKENS=8000` works on fixed-budget models; adaptive models use effort instead [V] — [best practices](https://code.claude.com/docs/en/best-practices); [costs](https://code.claude.com/docs/en/costs); [model config](https://code.claude.com/docs/en/model-config).
- Headless: `claude -p "prompt"` for CI, hooks and loops. `--bare` skips hooks, skills, plugins, MCP and CLAUDE.md for fast, lean runs. Cap with `--max-turns` and `--max-budget-usd`. `/schedule` runs cloud scheduled tasks while the laptop is closed. `/loop` runs inside a session, but "don't leave one going in a long conversation" [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- Measuring: `/usage` shows a session block with a `Prompt cache (main)` line (v2.1.251+), and attribution per skill, subagent, plugin and MCP server. It recommends a fix for any pattern behind 10% or more of recent usage (e.g. "Trim ~/code/api/CLAUDE.md · 49k tokens per request"); press `f` to apply (v2.1.305+). `/insights` analyzes up to 200 sessions for friction points [V] — [costs](https://code.claude.com/docs/en/costs).
- Team API rate-limit guide: 1-5 users at 200k-300k TPM and 5-7 RPM per user, down to 500+ users at 10k-15k TPM and 0.25-0.35 RPM [V] — [costs](https://code.claude.com/docs/en/costs).

### Inferences
- Superseded advice to flag: "context is the main constraint, manage aggressively," "use subagents to protect context," and the "think hard / ultrathink" ladder (2025-era Anthropic blog). The current rationale for `/clear` is answer quality and cost, not running out of context.
- Newport mapping. `/clear` per task equals *single-tasking and residue removal*. Plan mode or SPEC.md equals *planning every minute / time-block plan*. Hooks and Stop-hook checks equal *rituals that remove willpower decisions*. A short CLAUDE.md equals *drain the shallows*. Model and effort choice equals the *any-benefit mindset* applied per task.

### Gaps
- The default auto-compact threshold per model is on the model-config page beyond the portion read (not captured).

## Usage limits, batching, and windows as time blocks

### Takeaway
Subscription plans meter Claude Code in a rolling 5-hour window plus a weekly window, shared with chat and Cowork. That structure suits deliberate time-blocking. For API-side bulk work, the Message Batches API gives 50% off for jobs that can wait up to 24 hours, and the discount stacks with prompt caching.

### Cited Findings
- Team and Enterprise seats have a per-seat allowance on "a rolling five-hour window and a weekly window," shared with Claude chat and Cowork. "You've hit your session limit" and "weekly limit" apply across all models, so `/model` will not help. After an Opus- or Sonnet-specific limit, switching model family does. Since v2.1.234 Claude Code can wait and auto-continue after the reset (`autoContinueAtUsageLimit`) [V] — [costs](https://code.claude.com/docs/en/costs).
- History: weekly limits were announced 2025-07-28 and effective about 2025-08-28, expected to affect under 5% of subscribers. Unofficial launch estimates were Pro about 40-80 Sonnet hours a week and Max 5x about 140-280 Sonnet plus 15-35 Opus hours. Reported 2026 changes: 5-hour limits doubled on 2026-05-06, a temporary 50% weekly boost, and weekly limits 25% above the pre-May level since September [S, UNVERIFIED on primary; hour figures are stale or third-party] — [Portkey](https://portkey.ai/blog/claude-code-limits); [pasqualepillitteri.it](https://pasqualepillitteri.it/en/news/2494/).
- Message Batches API: asynchronous, 50% off input and output, results within 24 hours. The 1-hour cache is recommended for batches. Cache reads cost about 0.1x the base input price (secondary), so batch plus cache can approach about 95% off on a shared prefix (third-party arithmetic) [S] — [Anthropic batch docs](https://docs.anthropic.com/en/docs/build-with-claude/batch-processing) (not fetched); [dev.to](https://dev.to/gabrielanhaia/anthropic-message-batching-when-50-off-is-worth-the-latency-4jfc).
- Inside Claude Code, the docs' batching equivalent is `/batch` (5-30 parallel worktree units after you approve one plan) and `claude -p` loops over files [V] — [best practices](https://code.claude.com/docs/en/best-practices).

### Inferences
- Treat a 5-hour window as a deep-work block: plan and spec at the start, run the agents, review, then close with a shutdown ritual before the window resets. Heavy unattended runs can go to `/schedule` or off-hours so the human block is not spent waiting. This is *time-blocking* plus *batching*.
- Batching review (one review pass over several agents' PRs) is the attention analogue of the Batch API discount.

### Gaps
- Current official weekly-hour figures per plan are not published (Anthropic shows live bars in `/usage`). The 2026 limit changes are only from secondary sources.

## Spec-first workflows and shutdown-ritual analogues

### Takeaway
The docs explicitly endorse a spec interview leading to SPEC.md, then a fresh build session, then review against the spec. Session naming and resume, plan files that survive compaction, and the five pre-flight questions are concrete "shutdown" and handoff mechanisms.

### Cited Findings
- SPEC.md interview, then a fresh session; later "use a subagent to review the rate limiter diff against SPEC.md, check every requirement is implemented and the listed edge cases have tests" [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- The plan written in plan mode is re-injected from disk after compaction. SessionStart hooks matching `compact` can re-add context [V] — [context window](https://code.claude.com/docs/en/context-window).
- Ask for evidence (the command run and its output, or a screenshot). "For a session you weren't watching, it's also the only evidence you have." `/code-review` runs a fresh subagent on the diff; `/verify` builds and runs the app [V] — [best practices](https://code.claude.com/docs/en/best-practices).
- Cache-aware breaks: the first message after a break longer than the cache lifetime reprocesses the full context. `/compact` with a focus before stepping away, or `/clear` and resume from a written note [V] — [costs](https://code.claude.com/docs/en/costs).
- Addy Osmani, "How to write a good spec for AI agents" (Substack) exists [S, title only; not read] — [addyo.substack.com](https://addyo.substack.com/p/how-to-write-a-good-spec-for-ai-agents).

### Inferences
- An end-of-session checklist derived from the docs: (1) write or update the handoff note or SPEC status; (2) `/rename` the session; (3) commit or checkpoint; (4) stop `/loop` jobs and idle teammates; (5) `/clear`, or `/compact` with a focus if you will continue within the cache window; (6) for anything left running, confirm done-condition, check, permissions, caps and sign-off. This mirrors Newport's *shutdown ritual*, which closes open loops so residue does not follow you.

### Gaps
- No measured data found on token or rework savings from spec-first versus ad-hoc prompting.

## Measured data on token waste sources

### Takeaway
No independent, quantified breakdown of Claude Code token waste was found. Anthropic's docs name the mechanisms and give illustrative sizes. `/usage` attribution is the per-user measurement tool.

### Cited Findings
- Named waste sources: stale long context resent every turn; cache misses after breaks; `/compact` on huge contexts; idle `/loop`, goal check-ins and cross-session messages; subagent and teammate requests (agent teams about 7x); verbose tool output (10k-line logs, full test output); broad exploration from vague prompts; grep-then-read file discovery; re-correcting a failed approach (two failed attempts stay in the context Claude rereads) [V] — [costs](https://code.claude.com/docs/en/costs); [best practices](https://code.claude.com/docs/en/best-practices).
- Illustrative sizes: file reads about 1,100-2,400 tokens each; test output about 1,200; a subagent's 9,890 tokens compressed to a 420-token summary [V] — [context window](https://code.claude.com/docs/en/context-window).
- Example recommendation row: "Trim ~/code/api/CLAUDE.md · 49k tokens per request" shows that an oversized CLAUDE.md is charged on every request [V] — [costs](https://code.claude.com/docs/en/costs).
- METR: under 44% of AI generations were accepted, so most generations (and their review time) were wasted [S] — [getdx.com](https://getdx.com/blog/metr-study-on-how-ai-affects-developer-productivity/).

### Inferences
- The largest controllable waste is likely long, unfocused sessions plus cache-cold resumes, given the docs' emphasis and the "unexpectedly high spend usually traces back to long sessions that were never cleared or to Opus left as the default" statement [V] — [costs](https://code.claude.com/docs/en/costs).

### Gaps
- No public dataset found on failed-loop or retry token share, or on re-reading of files, in Claude Code sessions.
