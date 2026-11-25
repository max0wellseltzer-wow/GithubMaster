# Full reads: verification pass on key non-Anthropic sources (2026-11-20)

Tags: [V] = read on the primary page in full this session (curl + text extraction, or PDF via pdftotext). [S] = secondary/snippet. UNVERIFIED = not confirmed.
Access this session: metr.org, arxiv.org, www.trychroma.com, dbreunig.com, simonwillison.net, addyosmani.com, calnewport.com, ics.uci.edu all reachable. research.trychroma.com returns HTTP 403 "Forbidden" from the site itself; the same report is at www.trychroma.com/research/context-rot (canonical URL in its own BibTeX: trychroma.com/research/context-rot). Not reachable: sciencedirect.com, pubmed.ncbi.nlm.nih.gov, pubsonline.informs.org, researchgate.net, psycnet.apa.org, experts.umn.edu, ideas.repec.org, users.wfu.edu (proxy refusal or DNS failure).

## 1. METR RCT (July 2025) + 2026 follow-ups

### Takeaway
Read in full (blog + arXiv PDF + Feb 2026 update + May 2026 posts). 19% slower, 24% forecast, 20% post-hoc belief all [V]. Waiting = 4%, reviewing/cleaning = 9% [V]. Idle has no number in the text; it is only in Figure 6 (an image): "a somewhat higher proportion of their time idle". Two corrections: the Feb 2026 "30-50%" figure is about task submission, not invitations declined; the May 2026 survey median is "1.4-2x", not a flat "2x".

### Cited Findings
- Meta: blog "Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity", authors Joel Becker, Nate Rush, Beth Barnes, David Rein, dated July 10, 2025; paper arXiv 2507.09089. Read in full: yes. The blog now carries the banner "These results are out of date" and links to the Feb 2026 data [V] — [METR blog](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/); [arXiv PDF](https://arxiv.org/pdf/2507.09089)
- Design [V]: 16 experienced developers; repos "averaging 22k+ stars and 1M+ lines of code"; 246 real issues; tasks "average two hours each"; paid $150/hr; AI tools "primarily Cursor Pro with Claude 3.5/3.7 Sonnet". This upgrades the earlier UNVERIFIED Cursor/Claude detail to [V] — [METR blog](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/)
- Core numbers [V]: "they take 19% longer"; "developers expected AI to speed them up by 24%, and even after experiencing the slowdown, they still believed AI had sped them up by 20%". Experts forecast decreases of 39% (34 economics experts) and 38% (54 ML experts). The raw (unadjusted) difference is 34%; the regression gives 19% because AI-allowed issues ended up slightly harder — [arXiv PDF](https://arxiv.org/pdf/2507.09089)
- CI for the 19%: +2% to +39% [V] (stated in the Feb 2026 METR post) — [METR 2026-02-24](https://metr.org/blog/2026-02-24-uplift-update/)
- Screen recordings [V]: 143 hours were labeled, "representing 29% of the total hours spent by developers", at "∼10 seconds" resolution. With AI allowed, developers "spend a smaller proportion of their time actively coding and reading/searching", and more time "reviewing AI outputs, prompting AI systems, and waiting for AI generations… they also spend a somewhat higher proportion of their time idle, where their screen recording doesn't show any activity" (§3.2, 74 issues with valid recordings) — [arXiv PDF](https://arxiv.org/pdf/2507.09089)
- Time shares [V]: "approximately 4% of their time waiting on AI generated outputs" (C.2.9, on "the subset of 44 issues with valid labeled screen recordings"). "9% of time spent reviewing/cleaning AI outputs" (C.1.4). The idle % is not given in the text; it is figure-only (Fig. 6/19/21). One developer "spends time on Twitter" while waiting; another was "never waiting for more than like 20 seconds" — [arXiv PDF](https://arxiv.org/pdf/2507.09089)
- Factor count discrepancy [V]: the blog says "We investigate 20 potential factors… finding evidence that 5 likely contribute"; the paper abstract and §3.3 say 21 factors. The paper's table lists 5 "likely", 10 "unclear" and 3 "unlikely" — [METR blog](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/); [arXiv PDF](https://arxiv.org/pdf/2507.09089)
- The 5 likely factors, verbatim from the table [V]:
  - (1) Over-optimism about AI usefulness (C.1.1).
  - (2) High developer familiarity with repositories (C.1.2): "Developers slowed down more on issues they are more familiar with"; developers average 5 years and 1,500 commits on their repos.
  - (3) Large and complex repositories (C.1.3): repos "average 10 years old with >1,100,000 lines of code".
  - (4) Low AI reliability (C.1.4): "Developers accept <44% of AI generations"; the "majority report making major changes to clean up AI code"; 9% of time reviewing/cleaning.
  - (5) Implicit repository context (C.1.5): "AI doesn't utilize important tacit knowledge or context".
  - — [arXiv PDF](https://arxiv.org/pdf/2507.09089)
- Unclear-effect factors include AI generation latency (4% waiting) and "Trading speed for ease" ("Some developers report using AI is less effortful"; high Cursor retention: 69% kept using it after the study). Also "AI increasing issue scope": 47% more lines of code per forecasted hour in AI-allowed issues. Under-use was ruled out: "AI used in all but 16.4% of allowed cases" [V] — [arXiv PDF](https://arxiv.org/pdf/2507.09089)
- Feb 2026 follow-up [V]: "We are Changing our Developer Productivity Experiment Design", 2026-02-24, by Becker, Rush, Tom Cunningham, Rein and Khalid Mahamud.
  - Sample: 10 original + 47 new developers = 57; 143 repos; 800+ tasks; median 10 years of experience; paid $50/hr (down from $150/hr).
  - Estimates: returning developers "-18% with a confidence interval between -38% and +9%"; new developers "-4%, with a confidence interval between -15% and +9%".
  - Wording: "we believe it is likely that developers are more sped up from AI tools now… However… our data is only very weak evidence for the size of this increase."
  - Correction: "30% to 50% of developers told us that they were choosing not to submit some tasks because they did not want to do them without AI." That is task selection, not 30-50% of invitees declining. Recruitment difficulty is reported separately and qualitatively.
  - Time measurement: developers "would often work an unrelated task while waiting for the agent to complete its work"; time-spent is "unreliable for the fraction of developers who use multiple AI agents concurrently".
  - Side stat: "approximately 4% of GitHub commits are authored by Claude Code".
  - The post's first line says "20% slowdown" for the original study, though the original says 19%.
  - — [METR 2026-02-24](https://metr.org/blog/2026-02-24-uplift-update/)
- Earlier note's quote "That finding is now outdated" is from METR's X post, not the blog body. Not re-checked on X this session [S] — [METR on X](https://x.com/METR_Evals/status/2026355544668385373)
- May 2026 survey [V]: "Measuring the Self-Reported Impact of Early-2026 AI on Technical Worker Productivity", Joel Becker, 2026-05-11.
  - Sample: 349 technical workers surveyed Feb-Apr 2026.
  - Results: "median 1.4–2x change in the value in their work"; median self-reported speed change 3x; retrospective 1.3x (Mar 2025), 2x (Mar 2026), forecast 2.5x (Mar 2027).
  - Calibration: the early-2025 study "found that people overestimated AI's effect on their time spent on tasks by 40 percentage points on average"; METR staff gave the lowest estimates.
  - This corrects the earlier "median 2x" claim — [METR survey](https://metr.org/blog/2026-05-11-ai-usage-survey/)
- METR 2026-05-08 note "Task Substitution and Uplift" (Cunningham & Whitfill) formalizes "uplift on old tasks ≤ uplift in value ≤ uplift on new tasks". Worked example: 2x faster PRs gives +33% on old tasks and +50% on new tasks [V] — [METR note](https://metr.org/blog/2026-05-08-task-substitution-and-uplift/)
- No redesigned developer-productivity RCT result appears in METR's blog or research listings through 2026-11-05 [V for the listing] — [METR blog index](https://metr.org/blog/); [METR research](https://metr.org/research/)

### Inferences
- Deep Work ↔ AI agent: METR's idle/waiting slice plus "work an unrelated task while waiting" is attention residue made measurable. Generation waits invite switching, and felt speed (+20%) diverged from measured speed (-19%), so "busyness as a proxy for productivity" (Newport Ch. 2) applies directly.
- Since the 2026 data shows agent concurrency breaking time measurement, the human cost of parallel agents is now unmeasured by METR, not shown to be zero.

### Gaps
- Exact idle percentage: only in Figures 6/19/21 (images); not extractable from PDF text.
- The paper's §3.2 says 74 issues have valid labeled recordings while C.2.9 says 44 for the 4% figure. The paper does not explain this; possibly different subsets.

## 2. Chroma "Context Rot" (2025-07-14)

### Takeaway
Read in full at www.trychroma.com/research/context-rot. 18 models; focused ~300 tokens vs full ~113k tokens: "Across all models, we see significantly higher performance on focused prompts". One distractor already hurts and four compound the damage. Shuffled haystacks beat coherent ones across all 18 models. The earlier UNVERIFIED memory is now [V]. The report gives charts, not numeric accuracy tables, in its text.

### Cited Findings
- Meta [V]: Chroma Technical Report, July 14, 2025, by Kelly Hong, Anton Troynikov and Jeff Huber. It is "an evaluation across 18 LLMs" and holds "task complexity constant while varying only the input length" — [Chroma](https://www.trychroma.com/research/context-rot)
- Models tested [V]:
  - Anthropic: Claude Opus 4, Sonnet 4, Sonnet 3.7, Sonnet 3.5, Haiku 3.5.
  - OpenAI: o3, GPT-4.1, 4.1 mini, 4.1 nano, GPT-4o, GPT-4 Turbo, GPT-3.5 Turbo.
  - Google: Gemini 2.5 Pro, 2.5 Flash, 2.0 Flash.
  - Alibaba: Qwen3-235B-A22B, Qwen3-32B, Qwen3-8B.
  - Run details: 194,480 LLM calls in total; 8 input lengths × 11 needle positions; GPT-4.1 judge with >0.99 alignment to human judgment.
  - — [Chroma](https://www.trychroma.com/research/context-rot)
- LongMemEval [V]: 306 prompts from LongMemEval_s (after removing 38). Full prompts average "~113k tokens" and focused prompts "~300 tokens". Quote: "Across all models, we see significantly higher performance on focused prompts compared to full prompts." Claude models showed "the most pronounced gap", driven by abstentions under ambiguity. Thinking modes help but "we still see a performance gap" — [Chroma](https://www.trychroma.com/research/context-rot)
- Distractors [V]: "Even a single distractor reduces performance relative to the baseline (needle only), and adding four distractors compounds this degradation further." Distractor impact is non-uniform (distractor 3 worst in one setup). Claude had the "lowest hallucination rates" (abstains); GPT models had "the highest rates of hallucination" — [Chroma](https://www.trychroma.com/research/context-rot)
- Haystack structure [V]: "Surprisingly, we find that structural coherence consistently hurts model performance… Across all 18 models and needle-haystack configurations… models perform better on shuffled haystacks than on logically structured ones." — [Chroma](https://www.trychroma.com/research/context-rot)
- Needle-question similarity [V]: "performance degrades more quickly in input length with lower similarity needle-question pairs". Needle position: "Testing across 11 needle positions, we find no notable variation in performance for this specific NIAH task" (a contrast with Lost in the Middle). Repeated-words task: performance "consistently degrades across all models"; position accuracy is highest when the unique word is early — [Chroma](https://www.trychroma.com/research/context-rot)
- Conclusion [V]: "Whether relevant information is present in a model's context is not all that matters; what matters more is how that information is presented." — [Chroma](https://www.trychroma.com/research/context-rot)

### Inferences
- Deep Work ↔ AI agent: focused 300-token prompt vs 113k history = a deep-work block with only the task's materials vs a desk piled with every open loop. Distractors (topically similar but wrong) are the agent version of near-miss interruptions. Context engineering = "drain the shallows" for the context window.

### Gaps
- Exact per-model accuracy numbers are only in charts. No numeric degradation slope can be quoted from text.

## 3. Drew Breunig, "How Long Contexts Fail" and "How to Fix Your Context"

### Takeaway
Both read in full. All earlier UNVERIFIED numbers are confirmed [V]: >100k Gemini distraction, Databricks ~32k, 46 vs 19 tools, 39% average drop, o3 98.1→64.1. Corrections: the second post is dated June 26, 2025 (not 06-29, which is Willison's link date). The ">30 tools" threshold is for DeepSeek-v3 (RAG-MCP paper), not Llama 3.1 8B. The ~32k Databricks figure is in Breunig's own text.

### Cited Findings
- "How Long Contexts Fail", dbreunig.com, Jun 22, 2025; read in full. Four modes, verbatim [V]: "Context Poisoning: When a hallucination makes it into the context"; "Context Distraction: When the context overwhelms the training"; "Context Confusion: When superfluous context influences the response"; "Context Clash: When parts of the context disagree" — [Breunig](https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html)
- Numbers [V]:
  - Distraction: Gemini 2.5 Pro Pokémon agent: "as the context grew significantly beyond 100k tokens, the agent showed a tendency toward favoring repeating actions from its vast history rather than synthesizing novel plans".
  - Distraction ceiling: "A Databricks study found that model correctness began to fall around 32k for Llama 3.1 405b and earlier for smaller models."
  - Confusion: "a quantized (compressed) Llama 3.1 8b… with all 46 tools it failed, even though the context was well within the 16k context window… only… 19 tools, it succeeded." Also: Berkeley Function-Calling Leaderboard v3 "shows that every model performs worse when provided with more than one tool".
  - Clash: Microsoft/Salesforce sharded prompts: "average drop of 39%… o3's score dropped from 98.1 to 64.1"; quoted finding: "when LLMs take a wrong turn in a conversation, they get lost and do not recover."
  - — [Breunig](https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html)
- Oddity [V]: in the Clash section, Breunig says the cause "is Context Confusion": early wrong answers linger in context. Clash and confusion overlap in his own text — [Breunig](https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html)
- "How to Fix Your Context", Jun 26, 2025; read in full. Six tactics, verbatim [V]:
  - RAG: "Selectively adding relevant information".
  - Tool Loadout: "Selecting only relevant tool definitions".
  - Context Quarantine: "Isolating contexts in their own dedicated threads".
  - Context Pruning: "Removing irrelevant or otherwise unneeded information".
  - Context Summarization: "Boiling down an accrued context into a condensed summary".
  - Context Offloading: "Storing information outside the LLM's context, usually via a tool".
  - — [Breunig](https://www.dbreunig.com/2025/06/26/how-to-fix-your-context.html)
- Tool-count thresholds [V]:
  - RAG-MCP with DeepSeek-v3: tool selection "becomes critical when you have more than 30 tools"; "Beyond 100 tools, the model was virtually guaranteed to fail"; RAG-selecting fewer than 30 tools gave "as much as 3x better tool selection accuracy".
  - "Less is More": Llama 3.1 8b fails with 46 tools and succeeds with 19; a dynamic tool recommender improved Llama 3.1 8b by 44% on BFCL; power savings 18% and speed gains 77%.
  - Correction: "Llama 3.1 8B fails >~30 tools" conflates the two papers.
  - — [Breunig](https://www.dbreunig.com/2025/06/26/how-to-fix-your-context.html)
- Other numbers [V]: Provence pruner cut 95% of a Wikipedia article; quoted Anthropic multi-agent result (90.2% over single-agent Opus 4); "think" tool up to 54% improvement. Closing line: "Is everything in this context earning its keep? If not, you now have six ways to fix it." — [Breunig](https://www.dbreunig.com/2025/06/26/how-to-fix-your-context.html)

### Inferences
- Deep Work ↔ AI agent: poisoning ≈ a wrong assumption written into your notes that you keep re-reading; distraction ≈ re-living past work instead of thinking anew; confusion ≈ a cluttered toolbox (Newport's craftsman vs any-benefit tool choice maps to tool loadout); clash ≈ contradictory briefs. Fixes map to deep-work tactics: quarantine = one task per block, summarization = shutdown/ready-to-resume note, offloading = capture to a trusted list.

### Gaps
- None for the Breunig numbers. The underlying papers (Databricks, Less is More, RAG-MCP, Laban et al.) were not opened.

## 4. Liu et al., "Lost in the Middle" (arXiv 2307.03172)

### Takeaway
Read in full (arXiv PDF v3, 20 Nov 2023). U-shaped curve and closed-book 56.1% for GPT-3.5-Turbo [V]. Upgraded from [S].

### Cited Findings
- Meta [V]: Nelson F. Liu, Kevin Lin, John Hewitt, Ashwin Paranjape, Michele Bevilacqua, Fabio Petroni, Percy Liang (Stanford, UC Berkeley, Samaya AI); arXiv 2307.03172v3, 20 Nov 2023 (TACL 2024) — [arXiv](https://arxiv.org/abs/2307.03172)
- Abstract [V]: "performance is often highest when relevant information occurs at the beginning or end of the input context, and significantly degrades when models must access relevant information in the middle of long contexts, even for explicitly long-context models." Fig. 1 calls this "a U-shaped performance curve" (primacy and recency bias) — [arXiv PDF](https://arxiv.org/pdf/2307.03172)
- Numbers [V]:
  - "GPT-3.5-Turbo's multi-document QA performance can drop by more than 20%—in the worst case, performance in 20- and 30-document settings is lower than performance without any input documents (i.e., closed-book performance; 56.1%)."
  - Table 1, closed-book/oracle: GPT-3.5-Turbo 56.1%/88.3%; GPT-3.5-Turbo (16K) 56.0%/88.6%; Claude-1.3 48.3%/76.1%; Claude-1.3 (100K) 48.2%/76.4%; MPT-30B-Instruct 31.5%/81.9%; LongChat-13B (16K) 35.0%/83.4%.
  - Settings: 10, 20 or 30 documents (20 docs ≈ 4K tokens).
  - "Extended-context models are not necessarily better at using input context."
  - — [arXiv PDF](https://arxiv.org/pdf/2307.03172)

### Inferences
- Deep Work ↔ AI agent: serial-position effect for models. Put the goal and constraints at the top and restate the current objective at the end, like starting a block with the plan and ending with a written next step. Chroma's NIAH variant found no position effect, so the U-curve depends on the task (multi-doc reasoning vs simple retrieval).

### Gaps
- None for the cited figures.

## 5. Cal Newport, calnewport.com primary pages

### Takeaway
Read his own posts. Shutdown ritual (June 8, 2009) [V]; the "deep work" short definition and the Deep Work Hypothesis [V]; any-benefit vs craftsman [V]; time blocking (Dec 21, 2013) [V]; 5:30 stop time [V], but from the 2016 book post, while the original 2008 fixed-schedule post says "9 to 5".

### Cited Findings
- Shutdown ritual [V]: "Drastically Reduce Stress with a Work Shutdown Ritual", dated June 8, 2009 (updated Jan 26, 2023).
  - Steps: update master task lists from capture bins; read lists "in their entirety"; review calendar "for the next two weeks"; review plan.txt weekly plan; then say "schedule shutdown, complete."
  - Rule: if a worry arises: "I said the termination phrase. I wouldn't have said this phrase if I hadn't checked over all of my tasks, my calendar, and my weekly plan… Therefore, there is no need to worry."
  - Recipe: "something you can do in 5 minutes at the end of each day", "A phrase you say", and an agreement to answer any later work thought only by the steps.
  - The 2009 post cites no Zeigarnik or Masicampo research; that link is from the book (UNVERIFIED).
  - — [Newport 2009](https://calnewport.com/drastically-reduce-stress-with-a-work-shutdown-ritual/)
- Deep work definition [V]: "deep work, which I define to be the act of focusing without distraction on a cognitively demanding task" (2015-11-20). Hypothesis verbatim: "Deep work is becoming increasingly valuable at the same time that it's becoming increasingly rare. Therefore, if you cultivate this skill, you'll thrive." This upgrades the earlier UNVERIFIED hypothesis to [V]. The longer book definition ("Professional activities performed in a state of distraction-free concentration…") stays [S] — [Newport 2015](https://calnewport.com/deep-work-rules-for-focused-success-in-a-distracted-world/)
- Book structure, any-benefit vs craftsman, and 5:30 [V] (2016-01-05 post):
  - Rule #1 Work Deeply covers depth philosophies, depth rituals "and how and why to implement shut down routines".
  - Rule #3 Quit Social Media: "most people select digital tools using the any benefit mindset, which claims that you should use a tool if it can provide any benefit… you should instead use the craftsman mindset in which you only select the tools that provide the most substantial benefits to the things you find most important."
  - Rule #4 Drain the Shallows: "negotiate a deep-to-shallow work ratio with your boss, why you'll get more done if you stop working at 5:30 each day".
  - Upgrades the craftsman/any-benefit wording and the 5:30 time from UNVERIFIED to [V].
  - — [Newport 2016](https://calnewport.com/the-book-facebook-doesnt-want-you-to-read/)
- Fixed-schedule productivity [V]: original post 2008-02-15. "I work: From 9 to 5 on weekdays. In the morning on Sunday." Rules: "Choose a schedule of work hours that you think provides the ideal balance of effort and relaxation. Do whatever it takes to avoid violating this schedule."
  - Tactics: "I serialize my projects" (two queues, only the top item of each active); refuse; drop projects; "I'm not available" (email "only a few times a day"); "batch and habitatize"; start early.
  - Correction: the original stop time is 5 pm; 5:30 appears in the 2016 book summary — [Newport 2008](https://calnewport.com/fixed-schedule-productivity-how-i-accomplish-a-large-amount-of-work-in-a-small-number-of-work-hours/)
- Lineage [V]: "the demands of fixed-schedule productivity helped me develop what became my time blocking and shutdown ritual strategies" (2022-05-12) — [Newport 2022](https://calnewport.com/my-oldest-productivity-strategy/)
- Time blocking [V]: "Deep Habits: The Importance of Planning Every Minute of Your Work Day", 2013-12-21.
  - Method: "ten to twenty minutes every evening" to build the next day's blocks; leave room for corrections.
  - Payoff claim: "A 40 hour time-blocked work week, I estimate, produces the same amount of output as a 60+ hour work week pursued without structure."
  - Reactive work: "periods of open-ended reactivity can be blocked off like any other type of obligation", with secondary purposes ("process client requests; if I have downtime… work on project X").
  - — [Newport 2013](https://calnewport.com/deep-habits-the-importance-of-planning-every-minute-of-your-work-day/)
- A search snippet says he kept "9 to 5:30" while writing his thesis; that page was not read [S] — [search result, calnewport.com](https://calnewport.com/professio-sano-in-vitam-sanam-on-balancing-work-and-life/)

### Inferences
- Deep Work ↔ AI agent: shutdown ritual = session-end handoff (update task list, review plan, write next steps, then close the session). "Serialize my projects" = one primary agent thread per block. Time-blocking reactive periods = a scheduled "agent review block" with a secondary purpose while waiting. Craftsman tool selection = tool loadout / MCP minimalism.

### Gaps
- Book text itself not read: the four philosophies, "embrace boredom" details and the depth-score question stay [S].

## 6. Simon Willison, "Embracing the parallel coding agent lifestyle" (2025-10-05)

### Takeaway
Read in full. Review bottleneck and task categories confirmed [V]. Correction: he had not adopted git worktrees; he uses fresh checkouts, often in /tmp.

### Cited Findings
- Meta [V]: simonwillison.net, posted 5 October 2025, 12:06 pm — [Willison](https://simonwillison.net/2025/Oct/5/parallel-coding-agents/)
- Review bottleneck [V]: "AI-generated code needs to be reviewed, which means the natural bottleneck on all of this is how fast I can review the results." Also: "I can only focus on reviewing and landing one significant change at a time, but I'm finding an increasing number of tasks that can still be fired off in parallel without adding too much cognitive overhead to my primary work." — [Willison](https://simonwillison.net/2025/Oct/5/parallel-coding-agents/)
- Parallel task types [V]:
  - (1) "Research for proof of concepts" (no changes you plan to keep).
  - (2) "How does that work again?" (explanations of the existing system, worth stashing as future context).
  - (3) "Small maintenance tasks" (e.g. deprecation warnings: "No need to take a break from what you're doing").
  - (4) "Carefully specified and directed actual work": "Code that started from your own specification is a lot less effort to review."
  - — [Willison](https://simonwillison.net/2025/Oct/5/parallel-coding-agents/)
- Setup [V]: daily drivers Claude Code (Sonnet 4.5), Codex CLI (GPT-5-Codex), Codex Cloud (async, often from phone); local agents in "YOLO mode (no approvals)" only where malicious instructions can't get in. "I haven't adopted git worktrees yet: if I want to run two agents in isolation against the same repo I do a fresh checkout, often into /tmp." Riskier tasks go to async cloud agents. Endorses Josh Bleecher Snyder's "Send out a scout" — [Willison](https://simonwillison.net/2025/Oct/5/parallel-coding-agents/)

### Inferences
- Deep Work ↔ AI agent: Willison keeps one deep thread (the change he reviews and lands) and pushes only low-attention shallow work to parallel agents. That is Newport's deep/shallow split applied to agents: background agents get "shallow" tasks so the primary block stays deep.

### Gaps
- The "wiped out by 11am with four agents" line is not in this post. Osmani attributes it to Willison's conversation with Lenny Rachitsky (see §7); the podcast was not checked.

## 7. Addy Osmani, "Your parallel Agent limit" (2026-04-07) and "The Orchestration Tax" (2026-05-24)

### Takeaway
Both read in full. Earlier [S] claims confirmed [V]: background vigilance, reload cost, 3-4 thread ceiling, tracking review quality over agent count. Note: Osmani's on-page bio now says he is "a Member of Technical Staff at Anthropic, where he works on Claude Code", so treat him as Anthropic-affiliated, not independent.

### Cited Findings
- "Your parallel Agent limit", addyosmani.com, April 7, 2026 [V]:
  - On Willison: "fire up four agents in parallel, work until 11am, and you're wiped out for the day" (Osmani's paraphrase, from "a recent conversation with Lenny Rachitsky").
  - Background vigilance: "A lot of what makes parallel agentic work tiring isn't active cognition. It's background vigilance… I think of this as the ambient anxiety tax."
  - Reload cost: "Moving between agents means reloading a mental model: where this task started, what approach the agent settled on, what decisions you made thirty minutes ago… the cost isn't in the switch itself - it's in the recovery time."
  - — [Osmani](https://addyosmani.com/blog/cognitive-parallel-agents/)
- More from the same post [V]:
  - "Your cognitive bandwidth doesn't parallelize… evaluating, deciding, trusting, and integrating… are all single-threaded on your side of the loop."
  - Ceiling: "My ceiling for a typical session is somewhere around three to four threads depending on complexity."
  - Practice: "I've started treating long agentic sessions the way I treat deep focus work: time-boxed, with explicit scopes per thread". Example: a two-hour session with three threads, each scoped so its output can be reviewed "in thirty minutes per thread".
  - Calibration rules: "Start with one thread less than feels right"; "Watch your review quality, not your agent count"; "try scope reduction before count reduction".
  - — [Osmani](https://addyosmani.com/blog/cognitive-parallel-agents/)
- "The Orchestration Tax", May 24, 2026 [V]:
  - Framing: "You are the GIL of your AI agents"; Amdahl's Law, where "the serial fraction is the judgement".
  - Reloads: "Five agents is not 1x workload done five times. It is 5 cold reloads plus a background brain process."
  - Overload failure: the limit shows up as "shallow code reviews or… cognitive surrender".
  - Fixes: "Scale fleet to review rate" (backpressure; "a low single digit"); "Sort the work" (async isolated pile vs a judgement pile you must not parallelize); "Batch your reviews"; "Only spend the lock on judgement" (make agents prove "the boring 80%"); "Protect your serial time… close the laptop full of agents and just think hard about one single problem".
  - — [Osmani](https://addyosmani.com/blog/orchestration-tax/)

### Inferences
- Deep Work ↔ AI agent: Osmani has independently restated Newport. Time-boxed sessions = time blocking. "Protect your serial time" = deep-work block. "Batch your reviews" = batching shallow work. "Busy vs productive" = Newport's "busyness as a proxy for productivity". The ambient anxiety tax is the Zeigarnik/open-loop effect that the shutdown ritual is meant to close.

### Gaps
- None for the quoted claims. The Willison/Lenny podcast source was not checked.

## 8. Human-science primaries: Mark 2008 (read), Leroy 2009, Leroy & Glomb 2018, Masicampo & Baumeister 2011 (unreachable)

### Takeaway
Gloria Mark et al. 2008 was read in full from the UCI PDF [V]: interrupted people were faster with no loss of quality, but more stressed, and the paper has no 23-minute figure. Leroy 2009, Leroy & Glomb 2018 and Masicampo & Baumeister 2011 stay [S]: sciencedirect, pubmed, informs, researchgate, psycnet, umn and wfu were all blocked or refused.

### Cited Findings
- Mark, Gudith & Klocke, "The Cost of Interrupted Work: More Speed and Stress" (CHI 2008, 4 pages); read in full [V]:
  - Abstract: "context does not make a difference but surprisingly, people completed interrupted tasks in less time with no difference in quality… people compensate for interruptions by working faster, but this comes at a price: experiencing more stress, higher frustration, time pressure and effort."
  - Design: "Forty-eight subjects"; email task; interruptions by phone or IM; same-context vs different-context vs baseline; "Interruption frequency was set to two minutes".
  - Result: "After only 20 minutes of interrupted performance people reported significantly higher stress, frustration, workload, effort, and pressure."
  - The text has no 23-minute recovery figure, which confirms the earlier note that 23 min comes from elsewhere.
  - — [Mark et al. 2008 PDF](https://ics.uci.edu/~gmark/chi08-mark.pdf)
- Leroy 2009 (OBHDP 109(2):168-181), Leroy & Glomb 2018 (Org Science 29(3):380-397) and Masicampo & Baumeister 2011 (JPSP 101(4):667-683): primaries not reachable this session. Earlier [S]/[S-abs] tags stand — [sciencedirect (blocked)](https://www.sciencedirect.com/science/article/abs/pii/S0749597809000399); [PubMed (blocked)](https://pubmed.ncbi.nlm.nih.gov/21688924/)

### Inferences
- Deep Work ↔ AI agent: Mark's "faster but more stressed" matches METR's felt-vs-measured gap and Osmani's "never felt more productive… more tired than I ever been". Frequent agent check-ins (Mark's interruptions came every 2 minutes) feel efficient but load stress within about 20 minutes.

### Gaps
- Leroy/Glomb/Masicampo abstracts and effect sizes need sciencedirect.com, pubsonline.informs.org, pubmed.ncbi.nlm.nih.gov or psycnet.apa.org to be allowed in the session's network settings.
