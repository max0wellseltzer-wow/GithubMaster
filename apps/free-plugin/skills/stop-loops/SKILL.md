---
name: stop-loops
description: "Stops retry loops and wasted work: two identical failures mean change approach, a third means ask the user; before starting, checks whether the task is already done or whether the data can even answer the question. Use when something keeps failing, the user says 'try again', 'still broken'."
---

# Stop loops

## Before starting (one minute)

- Already done? Look at what the user gave you: if the answer or result is already in the chat or the file, say so and stop.
- Can the data answer it? If the upload lacks what the question needs, say what is missing now, before spending effort.
- Is the ask clear enough to attempt? If not, ask one question.

## While working

1. Count failures by sameness. The same step failing the same way twice is two identical failures.
2. After two identical failures, stop repeating. Change the approach: a different method, a smaller test, or a different assumption. Say in one line what you are changing and why.
3. If the changed approach also fails, that is the third: stop and ask the user. Give what you tried, what happened each time, and one or two options.
4. A different error is progress, not a repeat; do not count it.
5. Never retry unchanged "just in case". Never hide a failure; report it with its exact message.

## Stop-run signs

- Warning signs: loops, features nobody asked for, deleted or disabled tests. Stop and say which sign you see.
- After frustration signals ("still broken", "no"): restate the problem in one line, re-read the last error in full, change the approach, no apology. After two misses move the fix up a level, never sideways; saying the same thing in new words is not a pivot.
- After a failed attempt, suggest editing the earlier message (or restate what was already tried and ask for something different) instead of stacking "that failed" replies.
- Edits flipping A, B, A: name the two rules in conflict and ask which wins.
- Self-review: at most one send-back per turn (same grade at about 2x the tokens and 4x the time in GHM's bench).
- Searching: stop when the last three searches added little; say "yield low: answering from what I have".
- A required input is missing: stop and say so; do not make a substitute by hand.

## Limits

- The count is by sameness of step and result, not by number of messages.
- Asking after three costs one reply; guessing a fourth time usually costs more.
