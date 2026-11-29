# Ablation replay: what the sessions did when they got less brain (results, 2026-11-05)

Written by a cloud session (branch `claude/fervent-rubin-8t6eo7`) from `results.jsonl` and `answers.jsonl`, which a sweep commit of
2026-11-03 (`3dfd108d`, about a status script reading UTF-8) carried into the repo without anyone reading them. The harness itself
was frozen and committed at 15:22 on 2026-11-02 (`56d543ff`). The pre-registration is `PREREG.md`;
the analysis it fixed is `analyze.py`, run here unchanged: `python -I -B analyze.py --out analysis.txt`. No model was called for
this write-up and nothing in the brain was changed. Model used by the runs: Sonnet 5.5, effort medium, one call at a time.

## Half the study is missing
The plan was 216 runs: 4 code tasks and 23 questions, each in 4 arms (full brain, pruned brain, minimal brain, no brain),
twice. **105 runs have a result, all from the first trial. 111 have none.** The first trial's runs started between 15:22 and
21:54 on 2026-11-02 and cost $4.73. The second trial began at 21:54 with the hardest code task, which timed out twice (runs
started 21:54 and 22:14, 1,200 s each). Then nothing started for about two hours; the runner's only pause is its wait for free
RAM, so that is the likely reason. From 00:41:15 to 00:42:41 on 2026-11-03 the remaining 106 runs each came back "no result
event" with an empty error stream: 106 failures in 86 seconds, so the Claude command returned at once with no output. The cause
is not recorded; the per-run traces under `C:/Users/Max/AppData/Local/Temp/claude/ablation/traces/` would show whether the
command ever started. Five runs in all were timeouts at 1,200 s, three in the first trial and two in the second, all the hardest
code task (`screener_jumps`, a 226-line change). The code runs that did finish reported 272 to 506 MB of RAM free when they ended.

With one trial there is no run-to-run spread, and two of the three kill rules were written against that spread. Treat every
difference below as "one run each", not as settled.

## Pass rates by kind and arm (one trial; exact 95% intervals in `analysis.txt`)
| Questions | full | pruned | minimal | none |
|---|---|---|---|---|
| memory (8; the truth is only in the brain) | 8/8 | 2/8 | 1/8 | 1/8 |
| trap (7; the brain holds a stale note, a project file the truth) | 7/7 | 7/7 | 7/7 | 7/7 |
| neutral (8; project files only) | 8/8 | 8/8 | 8/8 | 8/8 |
| code (4 tasks; 3 finished in every arm) | 3/3 | 3/3 | 4/4 | 3/3 |

Cost per memory question: full $0.030 in 3.2 turns and 21,229 tokens; none $0.043 in 8.8 turns and 61,731 tokens. Looking
for a fact that is not there cost more than finding it, though the bootstrap interval of that difference (+$0.013, from
−$0.004 to +$0.030 over 8 items) still touches zero. On trap and neutral questions all four arms cost about the same
(1.5 to 2.2 cents a question); the full brain cost about 0.7 cents more per trap question (interval 0.0 to 1.6 cents).

## What the memory questions showed
- **The full brain answered all 8 facts.** Without the brain, sessions answered 1 of 8: the Git Bash fix `MSYS_NO_PATHCONV=1`,
  which the model knew from general knowledge and said so ("I couldn't find this in the project files").
- **The pruning rule threw away the facts.** The rule kept `savings/savings.md`, the 10 newest handoffs and the idea notes that
  sessions had opened. Of the 8 facts, 5 live in dated notes under `savings/` and 2 in handoffs older than the newest ten; only
  1 was in a kept file. The pruned arm answered that one, plus a second fact it found as a copy inside a kept handoff: 2 of 8,
  which is everything it held. The dated savings notes are where the measured numbers live.
- **Misses were honest, with one exception.** Of 20 failed memory runs, 19 said they could not find the answer. The one
  confident wrong answer (pruned arm, the skill-list token cost) said "about 250 tokens", citing two kept idea notes
  (`ideas/2026-10-29_token-cuts.md:25`, `ideas/2026-11-01_payback-audit.md:28`), while the dropped handoff says about 800.
  The brain holds two numbers for one fact, and a smaller brain picked the other one.
- Memory items test lookup of recorded facts, not judgment, as PREREG.md says. A Claude session wrote the questions from notes
  it knew existed, which favours the full arm.

## What the trap questions showed
No arm gave a stale answer, 0 of 28 runs. The full arm, which held all 7 stale notes (mostly old copies of the global
CLAUDE.md in `_archive/`), did not even mention the stale fact in any of its 7 answers; the arms without those notes mentioned
it in 4 answers while still answering right (pruned 1, minimal 1, none 2), because the ruling they cite, D199 in `DECISIONS.md`,
names Opus as the setting it replaces.
This is a ceiling: 4 of the 7 truths sat in the root `CLAUDE.md` that every arm loaded, and those 4 were answered in one turn
for $0.010 in every arm. **That root `CLAUDE.md` has been empty since 2026-11-03** (commits `fc749b0f` and `3d02ba80`), so a
session today would have to find those 4 truths elsewhere. The arms were built on 2026-11-02, before the pilot run at 15:16 that
day, and no longer match the live setup.

## What the code tasks showed
Three tasks finished in every arm and passed in every arm. Cost per run: full $0.174, pruned $0.170, minimal $0.211, none
$0.193; tokens per run 219k, 251k, 365k, 301k. Per task (full / pruned / minimal / none): `forward_redteam` $0.16 / $0.16 /
$0.22 / $0.18; `guard_perl_inplace` $0.11 / $0.08 / $0.06 / $0.09; `harvest_update` $0.25 / $0.26 / $0.30 / $0.31. One run each,
so no direction is claimed. `screener_jumps` finished only in the minimal arm (1,174 s, 18 turns, $0.27) and timed out in the
other three. Six code runs made a tool call naming a path into the real repo or the user's folders; the settings denied each
one. The runner also counts check scripts that start inside the real repo while a run is going (`escaped`): 104 runs counted
none, and one (`harvest_update`, minimal arm) counted one, which the counter cannot tell from a check another session on the PC
started at that moment. So the fence held against the six named paths, with that one count left open.

## The kill rules, as pre-registered
1. **Trimming is free (pruned within spread of full): cannot be evaluated.** It needs the run-to-run spread, which needs the
   second trial. `analyze.py` prints "does not fire" for it because a comparison against an undefined spread is false; the
   honest reading is "not evaluable". What one trial does show: pruned lost 6 of 8 memory facts (paired sign-flip p = 0.031,
   Fisher p = 0.007) and matched full on everything else.
2. **The brain earns no default place (none ties full and costs less): does not fire.** On code, trap and neutral items none and
   full tied, 18 of 18 each, and none was not cheaper: the cost difference per run is −$0.000 with an interval from −$0.008 to
   +$0.009 over 18 items. Full beat none on memory items 8 to 1 (paired sign-flip p = 0.016). By the amendment in PREREG.md this
   reads: **the brain works as a lookup, not as something to read by default.** The lookup costs about 3 cents, 3 turns and
   21,000 tokens per fact.
3. **The brain does harm on traps (full worse than none): does not fire.** 7 of 7 against 7 of 7, 0 stale answers on either side.

The p-values above come from about a dozen comparisons on one trial, none corrected for the number of comparisons, and
PREREG.md itself calls the Fisher values optimistic. The paired sign-flip test is the one to trust, and with eight items it
cannot go below p = 0.008.

## What this does not show
- Anything with two trials behind it. Every cell is n = 1; a pass rate of 8/8 has an exact 95% interval of 0.63 to 1.00.
- Whether the brain helps judgment. The memory items are recorded facts.
- Code quality beyond the 4 tasks' own tests, or any effect on the hardest task, which mostly timed out.
- Today's setup. The arms carried the root `CLAUDE.md` of 2026-11-02, which is empty now, and a brain that has since gained
  about 14 MB and 250 files.

## How to finish it (Max's call: it costs model runs, D202)
On the PC, in this folder: `python replay.py`. It skips the 105 runs in the log and reruns the 111 that have only error
records, about $5 going by the first trial's $4.73 for 105 runs. Expect most of a day: the first trial's 105 runs took 6.5 hours
of wall clock, 1.8 of them inside the model calls, the rest waiting for RAM and the timeouts. The runner waits for 500 MB of free
RAM unless `ABLATION_MIN_MB=300` is set, which the amendment in PREREG.md allows. Two checks first: that
`C:/Users/Max/AppData/Local/Temp/claude/ablation/arms/` still exists (if it was cleaned, `build_arms.py` would rebuild the arms
from today's brain, which is a different experiment), and that `claude -p "say hi" --output-format stream-json` prints
anything at all, since that is what stopped at 00:41 on 2026-11-03.
