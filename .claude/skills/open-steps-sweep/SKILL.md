---
name: open-steps-sweep
description: Sweeps the transcript for every open ask and promise into an evidence checklist. Use when asked "what's left", "are we done" or "did you do everything", after a compaction, and before a final report.
---

# open-steps-sweep

Max, 2026-10-18, after Claude listed 4 remaining steps and a transcript scan found 19: "scan the transcript to make
sure before moving on", then "Its odd that you wouldn't just check your self, you know your memory is not
sufficent. Why pretend to rely so much on me?", then "I don't care about your processes if you can not get other
instances to do the same. Create a skill instead". Memory after a compaction is a summary; the transcript is the
record. This skill reads the record.

## Procedure

1. **Sweep** (any instance, any project; it finds the newest transcript of the folder you run it in):
   `python <this folder>/sweep.py write OPEN_STEPS.md --since <when this stretch of work began>`
   It lists the user's own words, oldest first, and your promises that have no evidence yet (promise-ledger).
2. **Reconcile.** For each line: is it done? Tick it with evidence: `- [x] ... -- evidence: <sha / file / output line>`.
   Only what the user alone can do or decide becomes `- [~] ... -- waits on: <who / what>`; tell them exactly
   what to do, with your recommendation. Split a message that asks several things into one line per ask.
3. **Work the open lines**, in order, without being asked again.
4. **Before saying done:** `python <this folder>/sweep.py check OPEN_STEPS.md` must print `CHECK DONE`. Sweep
   again first (`asks --since ...`): the user may have added asks mid-turn while you worked.

## The tool

```
python sweep.py find                                # the newest transcript of the project you are in
python sweep.py asks [TRANSCRIPT] --last 40         # the user's own words (typed and mid-turn), newest last
python sweep.py asks --since 2026-10-18T16:00 --grep skill
python sweep.py promises [TRANSCRIPT]               # your promises with no evidence yet (needs promise-ledger)
python sweep.py write OPEN_STEPS.md [TRANSCRIPT] [--since ISO] [--last N]
python sweep.py check OPEN_STEPS.md                 # exit 1 while a line is open or ticked without evidence
python sweep.py --selftest                          # 6 checks
```

Pure stdlib. Reads transcripts read-only (`~/.claude/projects/<folder>/<session>.jsonl`). Skips tool results,
harness wrappers, agent hand-backs, task notifications, skill loads and compaction summaries; keeps mid-turn
(queued) messages, which are half of what a fast-typing user says.

## Uses and limits

- One line per message, not per ask: a message with three asks needs splitting by hand (step 2).
- Evidence is checked for presence, not truth; pair it with numbers-pass or receipt-report when it matters.
- First real run (2026-10-18, this session): 3 newest asks found exactly as typed; promise-ledger found 2 open
  promises, one of which ("come back to combining the two PLAN.md files") had crossed 2 compactions.

## Original description

Never let the user be the one who remembers what is left. Before you list remaining steps, say anything is done, end a long turn, or resume after a compaction, sweep the session transcript YOURSELF - every message the user typed or sent mid-turn plus your own open promises (via promise-ledger) - into a checklist where a line closes only with evidence, and `check` exits 1 while anything is open. Use this whenever the user asks "what's left", "are we done", "did you do everything I asked", "scan the transcript", "finish all old tasks", "don't move on until everything is complete", after any compaction summary, and before every final report of a multi-step session. Pairs with promise-ledger, finish-everything, max-inbox and skill-maestro.
