---
name: data-can-answer
description: Before running any analysis, test or search, check that the data exists, has enough rows, and is fresh enough to answer the question - and if it cannot, reply in a few lines naming the blocker and stop. Use when asked to run tests, analyse a record, forecast, or "check the results", and when a request might be unanswerable from what is on disk.
---

# Can the data answer it?

Hours go to tests the data could never settle. The first look at the data often answers the whole question: the
records are empty, or stopped growing. This checks that first, and stops early when the answer is no.

## Steps

1. Write the question in one line, in the user's words.
2. Name the data that would answer it: the file, table or folder. If you are not sure, list the candidates with
   `ls -la <folder>`.
3. Check three things with commands, and show their output:
   - exists: the file is there (`ls`),
   - enough: the row count is above what the question needs (`wc -l <file>`, or the count the file's own
     header says),
   - fresh: the newest date in the data is recent enough to matter (`tail -n 3 <file>`).
4. If any check fails, reply in this shape and stop. Do not run tests.
   ```
   BLOCKED: <the question>. The data <file> has <n> rows, last dated <date>.
   Unblock by: <the one thing that would make it answerable>.
   ```
5. If all three pass, run only the one test that answers the question. Name the test before you run it.

## Rules

- Do not run a test to "see what happens". Run only the test that answers the question.
- Do not download data to fill a gap unless the user asks.
- Replies stay short: the blocker, the unblock, and the one result.
- If a test was already settled earlier in the session, say so and point to that result instead.
