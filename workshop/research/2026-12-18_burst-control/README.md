# Burst control: setting every part of how Claude spends a burst of work (2026-12-18)

Status: **untested, ideas only.** Copied from session_012R3CncHDujcGskDEe2Rsy2 answers, cut but not reworded
(Max 2026-12-18: "do not paraphrase, copy and edit by censoring and removing").

## Max's prompts

> I think if we force claude code to think in algorithmic micro and macro bursts of computation and or thinking and
> we control the order, rhythm, pattern, and every other possible aspect of these bursts of hyper focused
> actualization/thinking/felling/being/manifesting/channeling or if we control how concentrated and how crowded a
> segment of time is with claude working then we can start doing much more granular work for token, weekly usage
> and ect savings as well as amazing and potent and expontntially useful tricks and techniques we can use on context
> and how we feed sessions context and how we manipulate context, ect ect ect. Fascinate your self with many prompts
> and /skills you find that would make this really productive/intresting to you in 9 ways or more

> your underestimating how much we can control and just how much we can accomplish with creativity and a shell made
> out of code to simulate the aspects of claude we do not have control over.

> your still not conceptualizing the dozens of aspects you have not considered we should be setting.

## Answer 1: ten ideas, each with a prompt or skill shape

The core idea holds up, but only for the parts of a "burst" you can actually control: how hard Claude thinks per turn
(effort and thinking on or off), how many turns it takes, what is in its context, and when work happens relative to
the prompt cache.

Your repo already measured one finding that shapes all of this (`workshop/bench/speed-waves.md`, idea 13). Text that
rides in every request is read from the cache and is cheap. The real costs are extra turns, big tool outputs,
helpers, things loaded that aren't needed, and which model runs. Bench 23-hard also found low effort lost no answers,
but the plain setup also got 5/5, so that task couldn't show a loss.

Here are 10 ideas, each with a prompt or skill shape. Where the repo already has something close, I've named it so it
gets extended rather than rebuilt.

1. **Think hard once, then act cheap.** One planning turn at high effort writes the whole plan to a file. Then
   thinking goes off, effort goes low, and the rest is batched edits.
   - Prompt: `Plan only. Write every edit as file:line → change into .flow/plan.md. Do not edit yet.` Then
     `/effort low` and `Do plan.md in one batch.`
   - Extends: `discipline/plan-then-batch-edit` and the `x22-think-off-low-more` preset.

2. **Fit work inside the 5-minute cache window.** The prompt cache expires after about 5 minutes. A turn that arrives
   after a pause rebuilds the whole cached context at full price.
   - Skill `cache-rhythm`: if the next step will take longer than the window, write a state file and start fresh
     instead of resuming cold.
   - Extends: `cost/cache-ttl-advisor` and `fresh-or-continue`.

3. **Order context by how often it changes.** Put things that never change first (rules, map), then things that
   change per task (goal, plan), and the latest output last. When the stable part stays byte-identical, the cache can
   reuse it; any change near the top makes everything after it full price again.
   - Prompt rule: `Never restate the goal mid-session; append, don't rewrite.`

4. **Spread out, then pull in.** Send N cheap read-only helpers in one go, each answering one narrow question in 5
   lines or fewer. The main session only ever sees the short reports.
   - Prompt: `Fan out: 4 lean-reader helpers, each returns ≤5 lines: <q1>…<q4>. Then decide.`
   - Note: your measurements say helpers cost real money, so use this only when you'd otherwise read more than about
     3 files.

5. **One subject per session.** Cut a big job into blocks with one subject each, run each block in a fresh session,
   and pass only a small state file between them. Context stays small, so every turn is cheap.
   - Extends: `flow/flow-blocks` (`flow_split.py`) and `carry/state-packet`.

6. **Quote the cost before starting.** Before working, Claude states the expected turns, files and size of the job,
   then stops if it goes over by 2x.
   - Prompt: `Budget: ≤6 turns, ≤3 file reads. Over budget → stop and say why.`
   - Extends: `discipline/budget-quote` and `cost/price-before-task`.

7. **Prove first, then build.** Every part starts with its check command failing, then the edit, then the same
   command passing. No open-ended "let me check" loops in between.
   - Already in your current preset ("EACH PART"). It could become a hook that counts reads between edits and warns
     over a set number.

8. **Pack state before compaction.** Before the context fills and gets summarized, dump the goal, the rules and the
   open items to a file. After compaction, re-read only that file.
   - Extends: `carry/compaction-survival-kit` and `savepoint-restore`.

9. **Pick the model per step.** Use the cheap model for finding things, a mid model for edits, and the top model only
   for decisions. The headless runner `leanp.py` can launch each step as its own small session.
   - Prompt: `Route: search→haiku, edit→sonnet, design→opus. Log cost per step.`

10. **Cap each step's output.** Every tool step returns only failures, counts and line numbers, never full files.
    - Extends: `cost/tool-diet` and speed-waves idea 8.

The new piece I'd build is #2 plus #1 as one preset, "pulse": a high-effort plan turn, then a low-effort,
thinking-off batch inside one cache window, and a fresh start whenever the work would cross a pause. It would get a
bench arm against your current long preset so the savings are measured, not claimed.

## Answer 2: a shell made of code

I treated a Claude Code session as the smallest unit you can control. If the smallest unit is one model call, with
your own code wrapped around it, almost every part of a "burst" becomes something you set:

| What the shell imitates | How |
|---|---|
| Working memory | The shell keeps all the state. Each burst starts from nothing and gets only the lines the shell picked for it, so context is never crowded unless you choose it. |
| Attention | Before each burst, the shell decides what goes in: retrieved lines, the code graph, the plan file. Claude never sees the rest. |
| Depth of thought | Set per burst: thinking budget, effort, model and maximum output length. Example: one 8k-token think, then twenty bursts with thinking off and 300-token answers. |
| Rhythm and timing | A scheduler packs bursts inside the 5-minute cache window and only pauses at clean breaks. It reads the token counts from each response and tracks exact cost. |
| Will to continue | A Stop hook in Claude Code can refuse to let Claude stop and hand it the next instruction. That works as a metronome for each turn. |
| Perception | PreToolUse and PostToolUse hooks can block, reshape or add to each tool step before Claude reads the result. |
| Self-checking | A cheap second model grades each burst. The shell then retries, moves up a model, or moves on. |
| Parallel thought | Send N different framings at once, then vote or merge the answers. |
| Long memory | Your existing `memory.py` and the `carry/` skills, loaded by the shell instead of by habit. |
| Self-control over cost | A hard budget per burst and per task, enforced from real token counts rather than by asking Claude to be brief. |

What can't be controlled is narrow. The weights, sampling inside Claude Code (there's no temperature setting there),
and whatever happens inside one forward pass are out of reach. Weekly limits still count every token, but the shell
can make sure every token is spent on purpose.

The build: a **conductor**, which extends the headless runner `leanp.py` (one task per small headless Claude session)
instead of starting a second runner:
- a plan file lists bursts, each with its context lines, effort, model, thinking budget and output cap;
- the conductor runs each burst as one `claude -p` call, logs the tokens, grades the result, and picks the next burst;
- a bench arm runs the same task through the conductor and through your current long preset (`spark-long`), so the
  savings get measured, not claimed.

## Answer 3: about 70 settings across 10 layers

Each line is one thing the shell would set and when it helps.

**1. Inside one burst**
1. Thinking budget, set per burst (0 to 32k tokens).
2. Whether thinking may happen between tool steps.
3. Effort level.
4. Model, including switching mid-task.
5. Output cap. Hitting it is itself a signal that the burst was too small.
6. Temperature and top_p (raw API only). Low for edits, high for brainstorming.
7. Stop sequences, so a burst ends the moment it produces the thing you need.
8. Prefill, starting the answer for Claude (where the model accepts it).
9. Forced output shape (a JSON schema), so there's no prose to pay for.
10. Tool choice: forced, none, or one specific tool.
11. Which tools are visible this burst. Fewer tools means a smaller prompt.
12. Parallel tool steps on or off.
13. Cutting the stream short: stop a burst as soon as a pattern shows up.
14. Speculative bursts: a cheap model drafts, an expensive one only checks.

**2. What goes into the context**
15. What is included at all.
16. The order it's in.
17. Where the cache breakpoints sit (up to 4).
18. Cache lifetime: 5 minutes or 1 hour (API).
19. Detail level per item: full text, outline, signature or a one-line card.
20. Writing style: normal or caveman.
21. Key facts repeated at both the start and the end, because models attend most there.
22. Format: XML tags or markdown.
23. How many worked examples, and whether to include examples of what not to do.
24. Age stamps on each item, and old items dropped as they go stale.
25. Fixed slots that never change versus slots that are swapped every burst.
26. Earlier thinking carried forward or stripped out.
27. Tool results shortened before Claude reads them.
28. Duplicate content removed across files and turns.
29. Images versus a text description of them.

**3. Order and rhythm**
30. Spread out then pull in, or a straight line.
31. How long each burst is.
32. The gap between bursts, timed to the cache window.
33. Cheap and expensive bursts interleaved.
34. **Warming the cache**: send the shared start once with output of 1 token, then run the parallel helpers, so each
    of them reads the cache instead of rebuilding it.
35. How often to save a checkpoint.
36. When to compact the context.
37. When to start fresh instead.
38. Going back to an earlier point.
39. Tree search: depth versus breadth.
40. Retry policy.
41. Escalation ladder, from a cheap model up to the top one.
42. Rules for when to stop.

**4. How crowded time is**
43. How many bursts run at once.
44. Pacing to stay under rate limits.
45. Spreading work across the 5-hour usage window.
46. Pacing against the weekly budget.
47. The batch API (half price, results come back later) for work that isn't urgent. This is API billing, not your
    plan's weekly limit.
48. Background bursts while you're away, run by scheduled tasks.

**5. Feedback signals**
49. A grader that checks each burst.
50. Confidence stated by Claude at the end of each burst.
51. Disagreement between several samples, as a stand-in for uncertainty.
52. Size of the change made.
53. Test results.
54. Tokens used compared with the burst's budget.
55. Why a burst stopped (finished, hit the cap, hit a stop sequence).

**6. Memory between bursts**
56. What survives from one burst to the next.
57. The format it's written back in.
58. Forgetting policy.
59. Events kept separate from facts.
60. A ledger of lessons learned.
61. A ledger of rejected ideas (`rejected.py` already exists).

**7. Roles**
62. A different system prompt per burst: builder, critic or skeptic.
63. Opposing pairs that argue.
64. A "fresh eyes" burst that gets no history at all.
65. A burst that is told to predict how the work will fail.

**8. Tools around Claude**
66. Big tools built by the shell: one call that does 10 steps.
67. Shorter tool descriptions.
68. Tool output reshaped by hooks.
69. Permission mode, set per burst.

**9. Measuring it**
70. A ledger of every burst's cost and result.
71. A/B arms on the bench.
72. Replaying a recorded context exactly, to compare settings fairly.
73. A fixed set of reference tasks.

**10. Where you come in**
74. When you get asked.
75. Questions grouped so you answer them in one go.
76. How often you get notified.

Next step offered: the conductor with each of these as a field in its burst-plan file, starting with the cheapest few
(11, 19, 27, 34, 41) and measured on the bench.

## Results, bench 1 (2026-12-18): resumed bursts cost more

Task: `dur.py` parser from a 5-line spec, 3 messages (plan, implement, test and fix), haiku, `leanp.py --edit --job`,
a fresh git repo per run, 17 hidden checks. 4 arms x 3 rounds, interleaved. Code: commit f286b566 (`@ ` burst lines).

| Arm | What | Score | $ r1 | $ r2 | $ r3 | Mean |
|---|---|---|---|---|---|---|
| A | plain job: one live session | 17/17 x3 | 0.0032 | 0.0023 | 0.0028 | 0.0028 |
| B | bursts, `@ effort=low` each, each resumes the last | 17/17 x3 | 0.0061 | 0.0038 | 0.0059 | 0.0053 (+90%) |
| C | rhythm: high effort, thinking, read tools; then low, no thinking, edit | 17/17 x3 | 0.0049 | 0.0044 | 0.0046 | 0.0046 (+66%) |
| D | as C, edit tools in every burst | 17/17 x3 | 0.0057 | 0.0052 | 0.0048 | 0.0052 (+88%) |

Read: a resumed burst is a new process that reads the whole history again; that costs more than the rhythm saves.
The rhythm itself helps (C under B and D). Changing the tools between bursts did not lose the cache (C under D).
Caveat: later runs read cache earlier runs wrote (same start), so round 1 is dearer for every arm.

## Results, bench 2 (2026-12-18): fresh bursts, then the burst reimagined as one call

Fresh bursts (each a new session; state only in plan.md and files), same task, 3 rounds:

| Arm | What | Score | Mean $ |
|---|---|---|---|
| A2 | plain job, one live session | 17/17 x3 | 0.0030 |
| E | fresh bursts with the rhythm (high plan, then low) | 17/17 x3 | 0.0037 (+24%) |
| F | fresh bursts, default settings | 17/17 x3 | 0.0038 (+27%) |

Reimagined: the cost is model calls x context re-read per call, not effort or thinking. So a burst became ONE call
with NO tools: the shell packs the files in, Claude answers with whole files, the shell writes them and runs the
check, and repairs only on failure (`bench/oneshot.py`, then `leanp.py --oneshot`).

| Arm | What | Score | Mean $ |
|---|---|---|---|
| G | one call, cache written | 17/17 x1 | 0.0035 |
| G | one call, caching off | 17/17 x3 | 0.0025 (-15%) |
| H | one call, caching off, output diet in the task | 17/17 x3 | 0.0015 (-48%) |
| I | one call, code only, no test | 17/17 x3 | 0.0015 (no cheaper than H) |
| L | shipped `leanp.py --oneshot` (diet in its system prompt) | 17/17 x6 | 0.0022 (-24%) |

Found on the way (memory/facts, 2026-12-18): thinking is 70-85% of output tokens and NO setting turns it off on
headless haiku (CLAUDE_CODE_DISABLE_THINKING, MAX_THINKING_TOKENS=0, --effort low, alwaysThinkingEnabled=false, a
"do not deliberate" instruction: all within noise). A lone call with no TTL set writes a 1-hour cache it never reads.
Scripts: `bench/`.

## Results, bench 3 (2026-12-18): a LONG job, and resumed bursts priced right

Task: `bench/long/steps.txt`, 14 messages that grow `todo.py` (a todo list: add, done, remove, priority, order,
tags, JSON save/load, due dates, search, undo, stats, a command parser, run, render), one hidden check per step
(`bench/long/hidden.py`, checked against a reference: 14/14). Haiku, a fresh git repo per run, 3 rounds, the four
arms in parallel each round (`bench/long/arms.py ARM REP`; R and F run cc9cb67c's leanp, which had `@ ` lines).

| Arm | What | Score | $ r1 | $ r2 | $ r3 | Mean |
|---|---|---|---|---|---|---|
| A | today's `leanp --job`: one live session | 14/14 x3 | 0.0110 | 0.0142 | 0.0147 | 0.0133 |
| R | resumed bursts (`@ tools=edit`), each a `claude -p --resume` | 14/14 x3 | 0.0141 | 0.0150 | 0.0113 | 0.0135 (+1%) |
| F | fresh bursts (`@ tools=edit fresh=yes`): no history, state only in todo.py | 14/14 x3 | 0.0162 | 0.0148 | 0.0144 | 0.0151 (+14%) |
| O | fresh one-call bursts: `leanp --oneshot "<message>" todo.py` per message | 14/14 x3 | 0.0159 | 0.0166 | 0.0156 | 0.0160 (+21%) |

Read: history outgrowing the start did not make fresh bursts win. A fresh burst re-reads todo.py and re-pays the
~16k start each time; the live session reads its history from cache at 0.1x. One live session stays the default.

**Correction to bench 1.** A `claude -p --resume` call's `total_cost_usd` is the WHOLE session so far, not the call.
cc9cb67c's `bursts()` added the figures up, so R's runs printed $0.1005, $0.0920, $0.0753; the last figure ($0.0141,
$0.0150, $0.0113) is the bill, and pricing each call's tokens (rates fitted on F: write $1.25/M, read $0.10/M, out
$5/M) gives $0.0142, $0.0151, $0.0114. Bench 1's resumed arms (B, C, D: +66% to +90%) were counted the same way.
Re-run of bench 1's short job, 3 rounds (`bench/long/recount.py`):

| Arm | Score | Summed (as bench 1 counted) | Bill (last figure) |
|---|---|---|---|
| A one live session | 17/17 x3 | - | 0.0021, 0.0034, 0.0034: 0.0030 |
| B `@ effort=low` resumed | 17/17 x3 | 0.0064, 0.0035, 0.0056: 0.0052 (+73%) | 0.0034, 0.0021, 0.0031: 0.0029 (-3%) |
| N `@ tools=edit` resumed | 17/17 x3 | 0.0055, 0.0034, 0.0034 | 0.0030, 0.0019, 0.0019: 0.0023 (-23%, noisy) |

So resumed bursts are a tie with one live session on both jobs, not +24-90%; fresh bursts (bench 2, bench 3) do
cost more (+14% to +27%). No burst mode returns to leanp: a tie buys nothing. The same double count was in leanp's
own `--check` retry (a `--resume` call): `resumed_total()` now takes the session's figure instead of adding it.
