# Research C: repo lessons on workflows / multi-agent / subagent cost / verification
Paths: G=/home/user/GithubMaster, A=G/workshop/archived/brain/brain (old brain notes). Hash = git commit in G.

## Cost / usage measurements
- First live githubmaster run: plan 6 agents 455k tokens, build 4 agents 442k (e67a4345). Dry run said FLOW OK after reaching only 1 of 6 phases.
- Earlier Workflow runs (Planvibes transcript, A/Planvibes/TRANSCRIPT (1).md:1972,2656,2688,2715,4190,4481,4672): 29 agents 4.2M tokens 68 min; 40 agents 3.0M; 34 agents 1.9M; 53 agents 4.9M; 40 agents 0.39M; 44 agents 2.2M; 62 agents 1.95M. Roughly 100k tokens per agent, ~1 hour wall.
- One 33-agent council (983 replies) cost $25+ (A/ideas/2026-10-29_token-cuts.md:132). Rule: agents x replies x 100k ctx x $0.20/M for reads alone; research reads go to a read-only reader or Sonnet, not Opus.
- Fan-out 1dc5b89b: 84 agents, $204 agents + $77 main (A/ideas/2026-10-31_open-tasks.md:49). General-purpose fan-out was $361 of 125 spawns in a week (A/ideas/2026-11-01_payback-audit.md:78).
- Multi-agent ~15x chat tokens, agents ~4x (A/ideas/2026-10-31_lean-protocol.md:178; usage-atlas/research_2_builders.md:31). Token use explained 80% of BrowseComp variance.
- Official: workflow script keeps intermediates out of Claude's context; warns at >25 agents or >1.5M projected tokens; /effort ultracode plans a workflow for every task (A/library/lean-study/evidence/research2_official_b.md:26).
- Cache TTL: subagents, workflows, forks get 5 min cache unless CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL set (usage-atlas/research_1_anthropic.md:78). Ticket 26 (7a43777c): one-shot launchers default to the 5-minute cache.
- Per-helper first reply: Sonnet helper median $0.022, first ctx ~11k tokens (140 helpers; A/ideas/2026-11-01_model-routing.md:11). Subagent start rows: Opus $0.075, Sonnet $0.046, Fable $0.273 (lean-protocol.md:44-47). Briefs are NOT the cost: median ~430 tokens (lean-protocol.md:104).
- Subagent start in cost per 1,000-token start item: $5.5 per subagent start (173 spawns) (payback-audit.md:7).
- Median $2.28 (general-purpose) vs $0.24 (lean-worker) is not controlled; saving unmeasured (token-board.md:63).
- Verifier subagents: 31 runs, $66, open question whether they found real defects (open-tasks.md:46); numbers-auditor + edge-adversary 5 runs $3.71, reports held DIFFERS/NO SOURCE, defects unconfirmed (token-board.md:38).
- bench fix: helpers' own transcripts must be billed or the lead's row hides their cost (ff15aef9, "bench: count what helpers cost").

## What failed in live runs
- Weekly usage limit hit mid-workflow: 5, 17 and 12 agents errored ("You've hit your weekly limit"), only partial work (Planvibes:2656,2688,2715). Plan for resume; check limit headroom before big fan-outs.
- Resume works: Workflow({scriptPath, resumeFromRunId}) replays agents whose (prompt, opts) are unchanged from cache; edit script and re-invoke (Planvibes:1196,1214,1971). Journal at subagents/workflows/wf_*/journal.jsonl has one result line per agent.
- Generic dry-run stubs stop at the script's own validation: dry run reached 1 of 6 phases yet printed FLOW OK. Fix: fixtures (<name>.fixture.json {args,stubs}) per workflow, --selftest requires all phases reached (e67a4345).
- Scout/Distill asked the human questions the repo answers; fix: Scout answers open questions with evidence, judge drops them (3fe44bb0).
- Concurrency cap CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS refuses extra agents and says do not retry; 1 of 3 tasks lost (A/ideas/2026-10-31_axis-ledger.md:10). Cap and stagger judged DEAD.
- Subagent damping prompt: 0 spawns in 16 runs, $3.02 vs $3.20, not applied (token-board.md:28; handoffs/archive/2026-11-01_0858_0f77bdf2.md:9). Limit: tasks did not tempt a spawn.
- Wave 1 build workflow: sessions waited many idle notes on it, 17 of 19 packages committed; "ticket 19: 8 of 10 built, meter floor not met" (git 4f71ee53, ff15aef9). Long waits cost idle-session churn.
- "Six new pieces each built, reviewed, fixed and confirmed by separate agents" still needed a 2nd and 3rd reading: 18 faults, then 31 faults found (ff15aef9, f3cc018b). One review pass is not enough.
- 1 of 10 task lost under a trim hook timeout (axis-ledger.md:50).
- First live forge card (2ef12ebc, well:1 all-work-pushed) stopped after the plan; no build phase run.

## Verification lessons
- Verifier can be wrong: "Honesty verifier was wrong; fixed. Same failure mode hit sql and intervals" (axis-ledger.md:28).
- "verify" commits per package (git log 'X verify:'): each found real faults after build: hook_canary deny needs the hook's reason (fc722f2c), tally regex took last-test.txt (cb6aef25), etc. Pattern: separate verifier agent per package, with planted-bug selftests (32 of 33 planted bugs caught, ff15aef9).
- Judge each piece by its group, and judge against live presets/same-round control (e074f66a, 1969929b, 02ab9cc8: count judged against README's own number, not a copy).
- Forge strangers: newcomer, cost, max-taste, breaker, future, plain, twin, constitution, other-agent; each blind to the others (G/workshop/build/forge/README.md:65,80). "lessons" = a stranger finding recurring in 2+ runs, fed to next Plan/Build (README:54).
- The 0-token checker dry-runs a workflow with schema-shaped stub agents: agents per phase, required-within-properties, runaway loops (c82e12f2).
- Fixture lesson: first live run stood in for a test; ship a fixture with every script the writer writes (e67a4345).
- Whole-workflow check on a stranger machine: installer test passed but was not a stranger's run because GHM_HOME was set (G/workshop/research/2026-11-30_refresh/README.md:11).
- x-tool-diet / stack arms: a cheaper arm got 1 of 3 runs WRONG; always compare right answers, not just cost (G/workshop/vaults/wayfinder/first-whole-preset/22-the-x-stacks.md:62).

## Max's stated preferences
- D199 (2026-11-02, A/_me/DECISIONS.md:199): "mostly sonnet ... very very rarely haiku"; subagents stay Sonnet, Opus only when Max picks with /model. Evidence: Sonnet medium passed 10/10 real tasks.
- D197 (2026-10-31): "let sessions lower subagent models and effort themselves and just make it so they care about both token savings and doing a splendid job".
- D198: "go with your recommendations ... then ask me again" - decide, don't ask.
- D201: "Remove unhelpful hooks and helpers"; "remove everything that can go"; subagents Sonnet medium, Plan and statusline agents denied.
- D180: rules are "design hints", never enforced; ask before adopting a hint.
- Global CLAUDE rule: subagents give short reports, prefer Explore for search; read slices not whole files (A/_archive/2026-10-30_*_global-CLAUDE.md:58).
- Default helpers: apex-reader / apex-worker (sonnet, x-apex four-turn rules: batch greps, batch reads <=80 lines, edits, check once, report only requested lines, End: RESULT) (G/.claude/agents/apex-worker.md; 1fc3ff2d).
- lean-reader = Read and Write only; mod routes general-purpose to lean-worker unless web/MCP/nested agents needed (token-board.md:63).
- Brain CLAUDE.md: ask Max before saving memories/rules/protocols/plans as files; no unasked work.

## Unbuilt ideas / TODOs
- Test whether verifier subagents find real defects vs cost (open-tasks.md:46).
- Fan-out: test concurrency cap vs free RAM and hook timeouts; mem_gate.py before heavy jobs; roster.py --idle-plan / undertaker.py to close idle sessions (open-tasks.md:49).
- /btw cost: forks full context? cache reads? (handoffs/archive/packet_2026-11-01_946c83a1/EVERYTHING.md:67).
- Subagent damping + parallel-calls prompt block, benchmark ~$1-2 (ten-picks-tests.md:79); omitClaudeMd on custom subagents (ten-picks-tests.md:34); fork vs fresh subagent re-discovery cost has no numbers (research_2_builders.md:123).
- Pushdown formula: subagent wins when n large, report small (research_5_crossfield.md:67).
- branch-sieve.js dry-run only, "not yet run live" (e67a4345).
- Forge: lessons feed, strangers, STALLED idea marking after 7 days; only well:1 card exists (G/workshop/build/forge/cards/2026-12-02_all-work-pushed.md).
- Slot 9 question: do preset workflows say "run the tests" in prose instead of a piece (32-the-forge.md:381).
- Ultracode/workflow warnings in /usage (>25 agents, >1.5M tokens): build the same guard into the checker.
