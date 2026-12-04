type: research
status: closed
blocked-by: none

## Question

Max, 2026-11-28: brainstorm adjacent, parallel, reflected, perpendicular and opposite functions to, for, as and because of GithubMaster that are no-brainers to build on it; build the 10 most productive and 11 each of most fascinating, favorite, creative and inspired; then double the brainstorm, mined from the prompts, harnesses and protocols found in the repo and many outside sources. "yes save all ideas in the repo".

## Resolution

★ = built in PR #78. Tags: `[repo:<where>]` mined from GithubMaster's own rules, harnesses and protocols;
`[ext:<source>]` mined outside. Of the outside sources about 11 were fetched (Claude Code hooks reference and docs
index, awesome-claude-code, code-maat, git-absorb, git-branchless, pre-commit-hooks, gitleaks, danger-js,
git-extras, SWE-agent); web search was down, so the rest are a helper's recall of them, to verify before building.
mirror.agents (26) only prints its AGENTS.md block: rules.base refuses a session that writes a rule file.

## A. OPPOSITE of GHM (it installs, guards, adds)
1. ★ mirrorGHM unapply — uninstall a piece (no piece has an uninstaller today) [repo:presetGHM docstring]
2. ★ dry.switch — read-only session: flag file blocks every write [ext:OpenHands sandbox mode]
3. worktree janitor — find merged/abandoned session worktrees, remove safely [ext:docs worktrees]
4. retire workspace — archive a workspace: strip hooks, keep notes, one tag
5. permit-lister — opposite of guard: from denials, propose which commands are safe to allow [ext:PermissionDenied hook]
6. ★ tombstone.names — remember what was deleted on purpose so nobody rebuilds it [repo:no-rebuild rule]
7. ★ undo.edit — per-edit undo ring [ext:git-branchless undo]
8. "forget" — expire stale memory notes after N sessions unused [ext:spaced repetition, retire half]
9. un-stack bench — leave-one-out by uninstall, not by arm [repo:bench --rent]
10. deny-diet — find deny rules that never fired in transcripts → candidates to drop

## B. REFLECTED (GHM aimed at itself / at its own outputs)
11. ★ mirrorGHM adopt — hand-wired workspace → which GHM pieces its hooks are
12. ★ mirrorGHM explain — every hook of a workspace in plain words, by event
13. ★ mirrorGHM catalog — JSON of all pieces for other tools and AIs
14. ★ mirrorGHM name — check a proposed piece name against conventions
15. ★ mirrorGHM card — a preset as one shareable page
16. ★ mirrorGHM badge — SVG health badge for README
17. hook self-audit — lint settings hooks: unquoted vars, no timeout, path traversal [ext:hooks.md security]
18. hook replay harness — replay recorded hook JSON through every hook, diff exit codes [ext:hooks.md exit codes; repo:bench --hindsight]
19. "why didn't it fire" tracer — matcher → verdict for one tool call [ext:docs debug-your-config]
20. instruction-load tracer — which CLAUDE.md/rules loaded, when, how big [ext:InstructionsLoaded hook]
21. skill budget meter — bytes of skill descriptions loaded at start [ext:docs skills; repo:startload]
22. ★ words.coined — coined terms used across pages but missing from README Words table [repo:README Words]
23. practices staleness — practice rows Max hasn't re-read since date X [repo:practices "not re-read since 11-17"]
24. incidents→guard drafter — each OPEN incident line → skeleton guard + selftest case [repo:incidents.txt]
25. bet reminder — evolveGHM bet with no settlement after N bench runs → nag [repo:changes.txt]

## C. PARALLEL (same idea, other agent or other world)
26. ★ mirror.agents — workspace rules printed as AGENTS.md block for Codex/Cursor/Gemini [ext:AGENTS.md convention]
27. one-source rules — CLAUDE.md + AGENTS.md generated from one file + drift check [ext:AGENTS.md]
28. cursor path-rules — memory notes → .mdc glob rules [ext:Cursor rules; repo:memory.graph]
29. pre-commit-framework bridge — export checks.txt as .pre-commit-config.yaml [ext:pre-commit]
30. CI mirror — checks.txt → GitHub Actions workflow running the same gate
31. devcontainer mirror — readyGHM tool list → devcontainer.json
32. ★ conflict.markers — merge-marker check [ext:pre-commit-hooks check-merge-conflict]
33. ★ secrets.write — secret scan before a file lands [ext:gitleaks, detect-private-key]
34. ★ bigwrite.cap — no huge/binary writes [ext:check-added-large-files]
35. ★ mainpush.refuse — no push to main [ext:no-commit-to-branch]
36. danger rules — "src changed, no test changed", "lockfile without manifest" [ext:danger-js]

## D. PERPENDICULAR: TIME axis
37. ★ watch.since — commits that arrived since last session
38. ★ watch.churn — hotspots [ext:code-maat]
39. ★ watch.age — code half-life by folder
40. ★ watch.rhythm — weekday × hour heat grid
41. ★ watch.timeline — commit sparkline, streaks
42. ★ watch.reverts — what was tried and backed out
43. ★ watch.retro — weekly retro [ext:git-extras standup/summary]
44. ★ watch.todos — TODOs added in last 10 commits
45. ★ capsule.date — message to a future session on a date
46. ★ timebox.minutes — a session with a deadline [repo:Deep Work research; ext:Pomodoro]
47. ★ breath.commit — 8 turns without commit → savepoint nudge
48. compaction diff — what PostCompact summary dropped, re-inject pinned facts [ext:PostCompact hook]
49. instruction refresh — re-inject 5 hardest rules every 30 turns [ext:instruction drift]
50. StopFailure flight recorder — API error mid-turn → resume note [ext:StopFailure hook]

## E. PERPENDICULAR: PEOPLE / OWNER axis
51. ★ guide.steps — "how do I" → numbered exact steps [repo:owner's preferences]
52. ★ guide.terms — owner's coined words explained on use
53. ★ guide.why — why a file exists, from git
54. ★ watch.mood — owner sounds stuck → slow down, restate, re-read error
55. ★ watch.authors — bus factor per folder [ext:code-maat ownership]
56. plain phone ping — Notification hook: "Claude needs your yes/no on X" in plain words [ext:Notification hook]
57. owner output style — plain words + risk line + cost line [ext:output styles]
58. traffic-light statusline — green/amber/red from guard hits [ext:awesome-cc status lines]
59. Feynman diff — rewrite a diff for a non-technical owner [ext:Feynman technique]
60. ★ decide.log — `decide:` → dated decision line [ext:ADR]
61. park-it inbox — `park:` side ideas into inbox.md without derailing [ext:GTD]

## F. PERPENDICULAR: SPACE / code-shape axis
62. ★ gravity.fanin — most-imported files: read first [ext:Aider repo map]
63. ★ orphans.unref — files nothing names
64. ★ entropy.zlib — generated/minified blobs not to read
65. ★ coupling.git — "X usually changes with Y" on edit [ext:code-maat temporal coupling]
66. ★ firstlook.repo — one-screen orientation of any repo
67. ★ recent.files — where you left off
68. nested CLAUDE.md drafter — per-folder notes from fan-in [ext:docs large-codebases]
69. symbol-exists check — a called function must exist in repo or installed package [ext:hallucinated APIs]
70. slopsquat guard — new dependency name must exist in local index/lockfile [ext:package hallucination]

## G. ADJACENT: TESTS and truth
71. ★ claims.tests — "tests pass" without a test run → sent back [ext:overconfident done; repo:self-sweep harness]
72. ★ mutate.flip — mutation probe [ext:mutmut/Stryker]
73. ★ twice.diff — nondeterminism finder
74. ★ golden.snap — approval/snapshot tests [ext:approval testing]
75. ★ chaos.env — env perturbation finds hidden deps
76. ★ tests.lastfail — failed-last-time first [ext:pytest --lf]
77. test-tamper guard — edit removing asserts / adding skip in a "fix" task → owner OK [ext:reward hacking]
78. flaky triage — failing test rerun 3× labelled flaky/real before "fixing" [ext:flaky detection]
79. test impact — changed file → tests via import graph, run only those [repo:lift.changed]
80. property nudge — new pure function → suggest 1 property [ext:Hypothesis]
81. placeholder scan — "...", TODO, `pass` stubs in diff before Stop [ext:early-stop laziness]

## H. ADJACENT: output, cost, context
82. ★ ansi.strip — color/progress codes out
83. ★ trace.frames — traceback cut to repo frames
84. ★ json.skeleton — big JSON → shape
85. ★ prompts.log — last prompts survive /clear
86. ★ recipe.bash — replayable script of what a session did
87. per-task cost ledger — spend tagged by prompt [ext:awesome-cc usage]
88. context-fill gauge — warn at fraction, suggest fresh session [ext:context rot; repo:budget.fresh]
89. rules-first reorder — injected context ordered rules first, task last [ext:lost in the middle]
90. capped viewer — 100-line windows with position marker [ext:SWE-agent ACI; repo:reads.fence]

## I. ADJACENT: limits and protocols (human protocol → agent protocol)
91. ★ wip.cap — Kanban WIP limit on uncommitted files [ext:Kanban]
92. ★ scope.path — session fenced to one folder [repo:goal.line]
93. ★ envdump.refuse — no env/secret printing into transcripts
94. andon cord — any piece pulls a stop flag; every call refuses until owner clears [ext:Toyota andon]
95. pre-mortem — risky task: 3 "how this fails" lines the Stop gate re-reads [ext:pre-mortem]
96. five whys — failed check → 5-line causal chain required before retry [ext:five whys; repo:loop.cycle]
97. rubber duck gate — fix prompt: explain bug in 3 sentences before first edit [ext:rubber duck]
98. sterile cockpit — during migration/force-op, defer side prompts [ext:aviation]
99. surgical time-out — 3 questions at start, before first write, before Stop [ext:WHO checklist]
100. OODA tick — every N calls one observe/orient line [ext:OODA]
101. devil's advocate — sycophancy brake: 1 reason the owner's plan may be wrong [ext:sycophancy research]
102. red-team reviewer — subagent with only the diff, job: break it [ext:red team]
103. plan checkbox gate — plan file with boxes; Stop refuses unticked/unexplained [ext:Devin planners]
104. subagent receipt — SubagentStop requires files/claims/unverified lines [ext:SubagentStop; repo:lead-helpers card]
105. brief checker — spawn prompt missing goal/scope/done/format → refused [ext:docs sub-agents]
106. done-gate on tasks — TaskCompleted refused without test since last edit [ext:TaskCompleted hook]
107. parallel-batch auditor — PostToolBatch: did parallel edits collide [ext:PostToolBatch hook]
108. FileChanged tamper watch — tests/lockfile/.env changed by any writer [ext:FileChanged hook]
109. ralph cap — loop-until-green with hard iteration + cost cap [ext:Ralph Wiggum]
110. git-absorb helper — staged fixups into the right earlier commit [ext:git-absorb]
111. destructive-verb preview — before reset/clean/obliterate, list what would be lost [ext:git-extras]
112. unpushed alarm at Stop — commits on no remote [ext:git local-commits; repo:checkup "no remote"]
113. saving-language auto-pick — choose sutra/longrun/indra by task length [repo:languages VAULT]
114. tripwire as a kit — protocol-tripwire experiment → live guard that grades a protocol held [repo:wayfinder protocol-tripwire]
115. session-log PR bot — review session logs, open PRs with fixes [repo:insights software-factory]
116. measured-or-not linter — a number in docs with no bench row → flagged [repo:02-what-is-measured findings; ledger.cite]

## J. Seeds the helpers found that the list above did not hold yet
117. Setup / ConfigChange watch — a settings or hook file changed mid-session: say what changed [ext:hooks.md ConfigChange]
118. worktree owner lock — CwdChanged/WorktreeCreate: refuse writes in a folder another session owns [ext:hooks.md; repo:README Two sessions]
119. async test runner — after edits, tests run in the background and failures arrive next turn [ext:hooks.md async hooks]
120. memory linter — stale, contradicting or doubled lines across CLAUDE.md and memory notes [ext:docs memory]
121. .claude inventory — one screen: every hook, skill, rule, with its piece and last use [ext:docs claude-directory]
122. audit script generator — "check every file against rule X" as a rerunnable script [ext:docs workflows]
123. self security review — before commit, the session reviews its own diff for vulnerabilities [ext:docs security-guidance]
124. pre-commit pack picker — run only the checks that touch the changed files [ext:awesome-cc testing]
125. knowledge islands — files only one past author ever touched [ext:code-maat ownership]
126. owner digest — weekly plain-language "what changed" for a non-technical owner [ext:git-extras summary/standup]
127. plan-then-apply — the planner writes steps; the executor may not change the plan [ext:Aider architect/editor]
128. evaluator pass — a second pass grades the result against the stated done-criteria [ext:building effective agents]
129. pointers not bodies — memory keeps path:line pointers, fetched just in time [ext:context engineering]
130. atomic notes — one fact per memory note, backlink index [ext:Zettelkasten]
131. lesson resurfacing — a lesson note comes back after 1, 3, 7 sessions while still true [ext:spaced repetition]
132. 25-turn checkpoint — summary, check state, "go on?" before more edits [ext:Pomodoro]
133. scratch-only delete — rm accepts only paths under scratch/ [ext:poka-yoke]
134. slash-command allowlist — risky skills blocked when typed directly [ext:hooks.md UserPromptExpansion]
135. model-switch price — on /model, the price change said and a mid-task downgrade refused [ext:PreModelSwitch; repo:cache.keep]
136. teammate idle gate — a helper may not go idle until lint and scope checks pass [ext:hooks.md TeammateIdle]
137. herdr by another name — catch a variable, alias, renamed copy or script that calls herdr-core [repo:README herdr "Not caught"]
138. rewrite under new names — a rebuild that imports one helper from the old code [repo:README "Not caught without the judge"]
139. whole-preset meter — any preset's total cost against bare over a whole session [repo:wayfinder 02 findings, not measured]
140. real hook milliseconds — every hook timed in real sessions, not only on the bench [repo:wayfinder 02 findings]
141. answer-quality grader — exam answers graded beyond keyword match [repo:wayfinder 02 findings]
142. unmeasured-saving list — every claimed saving with no bench row, in one table [repo:05-tools-not-used-yet]

Built in PR #78: 54 (★), the 16 misplaced kits regrouped, and kits/hookkit.py. 88 of the 142 not built.
