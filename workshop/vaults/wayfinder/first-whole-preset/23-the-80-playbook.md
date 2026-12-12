type: playbook
status: open 2026-11-27 (written by cloud session 012R3Cnc on Max's ask; a plan with its evidence, not a result)

# 23: what to build next so the levers add up to 80% less usage, and where they cannot

## Max's words (verbatim)

- "keep going until you find the contest winner and multiple saved stackables and an amazing playbook for what to
  build next to synergize with everything that could literally cut our usage by 80%"
- "we can reach 80% under certain circumstances when we work cohesively togather."

## The answer in four lines

1. 80% less means paying one fifth. No single piece does that. The best whole preset on one model is -40%.
2. One measured pair already reaches it: work that ran on opus, done by sonnet with `lean-long`, same task, both
   right: $0.299 against $1.48 = -80%. It rests on 1 clean opus run, so it is a lead, not a receipt.
3. So 80% is a routing result (the right model, the right reader, the right moment), not a trimming result.
4. Routing is only safe with a task that tells a weak answer from a good one. That task did not exist until
   today. See "The task with headroom" below.

## The arithmetic

What is left after each lever multiplies. Three levers of -30% each leave 0.7 x 0.7 x 0.7 = 0.34, so -66%, not -90%.
Levers that cut the same tokens overlap: the second one finds less to cut. Every product below is a sum on paper
unless its line says it was run as one stack.

Where the money is on Max's PC (ticket 10): cache reads 47.6% of cost, cache writes 35.0%, output 17.4%.
Subagents 27.0%. So a lever on output alone can never pass -17%, and a lever on reads is worth the most.

## The levers, by size (measured ones first)

| # | lever | size | on what | evidence | state |
|---|---|---|---|---|---|
| 1 | cheaper main model where it still passes | -70% to -76% | wide task, cloud: opus bare 1.48 (1 clean run; 1.69-1.98 on the void label) vs sonnet bare 0.417-0.474 | `usage.txt`, ticket 17 | lead (1 clean opus run) |
| 2 | `lean-long` | -24% to -42% | long task sonnet -24% (ticket 20), wide sonnet -33% (17), haiku -42% (21-e7), PC long task 0.213 vs 0.399 (15) | 4 rounds, 2 machines | RECEIPT |
| 3 | 5-minute cache where nobody pauses (`race-short`) | -40% vs bare; about -10% on top of lean-long | wide task, sonnet, cloud, 5 runs | ticket 17 | RECEIPT vs bare; vs lean-long ranges touch |
| 4 | lookups answered from a small focused read (`recall.focus`) | -97% of tokens read, 30/31 right vs 31/31 | single-passage questions over notes | 21-e2 | SAVES, narrow |
| 5 | one skill found by a finder line instead of none | -47% to -57% | tasks that need that skill, haiku | 21-e68 | SAVES, narrow |
| 6 | wide reading handed to a haiku helper | -60% ($0.082 vs $0.206, same 29 answers) | one reading question, 1 run each | ticket 17, TESTS [helper] | lead |
| 7 | compaction fired at 140k-250k instead of late | -31% to -33% of all cost | simulated on Max's transcripts | ticket 10 row 5 | simulated; one live run of `compact.window` |
| 8 | no return to a dead cache after an hour | -10.4% of all cost (25.5% in the last 14 days) | 294 returns in Max's transcripts | ticket 15 | counted, no fix tested |
| 9 | fewer tools at start | -38% of start tokens (39,740 to 24,640) | cloud start | ticket 19 x20 | measured on start only |
| 10 | caveman ultra in one long question session | -13% | 8 questions, one session, sonnet | ticket 22 E2 | WINS there only |

What costs (do not stack these): high effort on the main loop +107% (21-preset); 60 skills listed +56% and +8,145
start tokens (21-e68); caveman core per short reply, cost per answered question up (21-e3, 22 E1); `packet.state`
as the carrier of facts, 14 of 32 kept (21-e1); indra core alone for lookups, 11/31 (21-e2); a 1-hour cache for
subagents +5.2% (10 row 10); layers on top of focus, 5.6x the tokens for the same score (21-e2).

## The circumstances where 80% is in reach

| circumstance | stack | on paper | what must hold |
|---|---|---|---|
| A. work now done on opus that sonnet passes | sonnet + `lean-long` | 0.299 vs 1.48 = -80% (run as one stack; 1 opus run) | the task with headroom shows sonnet does not lose answers |
| B. the same, and nobody pauses (a bench, a loop, a scheduled run) | sonnet + `race-short` | 0.267 vs 1.48 = -82% | the same |
| C. a question whose answer is one passage in the notes | `recall.focus` | -97% of tokens read | the question is a lookup; 1 of 31 answers lost |
| D. a long day with pauses, same model | `lean-long` x early compaction x no dead-cache returns | 0.70 x 0.69 x 0.90 = 0.43, so -57% | levers 7 and 8 are not live-tested; they overlap with lean-long's window |
| E. reading-heavy work, same main model | `lean-long` x helper on haiku | 0.70 x 0.40 on the reading part only | lever 6 is 1 run |

Where it is not in reach: one model, a short task, a setup that is already lean. The floor measured there is -40%.

## Working together (the part only Max can do)

Each line is a habit with its measured size. None is a rule until Max says so.

1. Pick the model per task, not per day. This is lever 1, the largest.
2. Ask a lookup as a lookup ("where is X", "what did we decide about Y"). It can then be answered by lever 4.
3. A pause over 5 minutes: fine on `lean-long`. A pause over 1 hour: start fresh with a handoff instead of
   returning. Returns after an hour were 10.4% of all cost.
4. One task, one session. /clear between tasks. Bare compacted 5 of 5 on the wide task; no lean entry did.

## Build order

Each step names its test and its quality floor before it is built (Max's rule). 5 runs a side: 3 against 3 gives
about 11% false wins (21-e0).

| step | build | test | quality floor |
|---|---|---|---|
| 1 | the task with headroom, kept honest | see the next section | bare right 3 to 7 of 10; `--keep` passes |
| 2 | `route.model`: a start line that names the cheapest model the task's kind has passed on | wide task and the headroom task, opus vs sonnet vs haiku, 5 runs each | right as often as the dearer model on the headroom task, within 1 of 5 |
| 3 | lever 6 as a receipt: `route.allowance` + a haiku helper | the 29-installers question, 5 runs a side, helper cost counted in | same 29 answers in every run |
| 4 | lever 7 live: `compact.window` at 140k vs 300k on the long cloud task | `long-cloud-exam.toml`, sonnet, 5 runs a side | every late question still right |
| 5 | lever 8: a Stop-time note that says "over an hour: hand off, do not return" | PC only; count dead-cache returns over 14 days before and after | none lost: no handoff may drop a planted fact (use 21-e1's planted facts) |
| 6 | finder line in the standing start, skills unlisted | 21-e68's three tasks plus one that needs no skill | the no-skill task costs no more than today |
| 7 | the stack of circumstance D run as one preset | long cloud task with a planted 6-minute and a planted 70-minute pause | all right; then, and only then, the product on paper is replaced by a number |

## The task with headroom

Why it matters: every task used so far is passed by bare at 100%, so "it stayed right" proved nothing about
quality. A piece that makes answers worse could not be caught.

Found 2026-11-27: `read-task/wide-resume-exam.toml` on haiku, sheet label `783ddb2e9482`.

| task | model | bare right | $ a run | note |
|---|---|---|---|---|
| wide-resume (two sessions, a handoff between) | haiku | 6 of 10 | 0.06-0.12 | in the band (3 to 7 of 10): the task with headroom |
| wide-four (one session) | haiku | 1 of 5 | 0.08-0.10 | too hard for a floor; usable to show a lift |
| wide-four | sonnet | 6 of 6 | 0.42-0.47 | no headroom (ticket 17) |

How it was kept honest:
- `benchGHM.py --keep` passes on both sheets: the repo as committed is graded WRONG, the kept reference RIGHT.
- The hidden test's name is in 0 of the 25 transcripts.
- Hazard, seen once: a resumed session searched the machine's stored transcripts (`~/.claude/projects`) for the
  first session's brief instead of reading the handoff. That run was graded WRONG. On a machine that keeps
  transcripts, a resume task can be answered without the handoff. Not fixed. Until it is, search each resume run's
  transcript for `.claude/projects` and drop a run that reads from there.
- Why the earlier 0 of 15 on this task was not headroom: those copies failed the selftests whatever the session
  did (no tracked files in a copy made from a worktree; fixed on master 2026-11-25 and here). Rows on label
  `fd814c2aa64f` are void for right and wrong; their costs stand as leads.
- Not known: why the 4 wrong runs were wrong (which of the four changes failed). The grade says pass or fail only.

What it is for: a piece's quality floor can now be stated as "right at least as often as bare on wide-resume,
haiku, 10 runs a side". With 6 of 10 as the base, a piece that drops answers to 2 of 10 or lifts them to 10 of 10
is visible; one that moves 6 to 5 is not. A `lift` piece can be shown on wide-four haiku (1 of 5).

## State on 2026-11-27

Done: the contest winner is the cloud start (`lean-long` / `lean-talk`) and a named preset for unattended runs
(`lean-short`); each contest preset's own line carries its result; the task with headroom exists.
Open: build steps 2 to 7 above. None is started.
