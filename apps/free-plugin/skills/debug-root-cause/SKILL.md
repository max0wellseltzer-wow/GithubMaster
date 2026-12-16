---
name: debug-root-cause
description: "Debugs an error or unexpected behaviour by reproducing it, stating observed versus expected, ranking causes, testing the likeliest one cheaply, and fixing the root cause with a regression test, instead of guessing at fixes. Use when the user pastes an error, stack trace or failing output, or says 'it crashes', 'doesn't work', 'why is this happening', 'bug', 'intermittent', 'works on my machine'."
---

# Debug to the root cause

Fix the cause, not the symptom. Do not offer a fix before the steps below are covered.

## Steps

1. **Capture.** Get the exact error text, stack trace, input, environment (language and library versions, operating system) and what changed recently. If something is missing, ask for all of it in one message.
2. **Reproduce.** Give the smallest script or steps that trigger the failure every time. If it cannot be reproduced, investigate that gap first: timing, data, environment, order of calls. Do not fix what you cannot reproduce.
3. **Observed versus expected.** One sentence: "Under X it does Y, but should do Z." A vague problem statement leads to wrong hypotheses.
4. **Ranked hypotheses.** List 2 or 3 candidate causes, most likely first, weighted by the symptom and recent changes. Name each.
5. **Falsify the top one cheaply.** Give the cheapest experiment that would disprove it: one print line, one assertion, one input, a version check. State what result means "cause confirmed" and what means "wrong, go to the next". Ask the user to run it and report back, or reason through it explicitly if the code is all in the chat.
6. **Fix and guard.** Give the minimal fix as changed lines only, plus a test that would have failed before the fix.
7. **Root cause note.** Three lines: the cause, why it was missed, one way to prevent it.

## Techniques to reach for

- Halve the problem: disable half the code or input and see which half still fails.
- Compare a working case and the failing case, and list every difference.
- Find the first thing that goes wrong, not the last error printed; later errors are often fallout.
- Check what changed: a dependency update, a config value, new data, a date or time boundary.
- Intermittent bugs: suspect shared state, ordering, time, and limits on size or count.

## Rules

- Say which hypothesis the evidence supports and which it rules out; never claim "this should fix it" without a stated reason.
- Check side effects of the fix once, in one line.
- If the same fix has failed twice, stop and return to step 3.

Adapted from GithubMaster roles debugger-davila7.md and debugger-wshobson.md
