---
name: flaky-test-verdict
description: Decide whether a test is flaky by repeated runs with a count and not by one pass. Use this whenever a test passes on retry and nobody knows why.
---

# flaky-test-verdict

1. Run the test twenty times in a loop and save each exit code.
2. Count failures and note the failure messages.
3. If failures occur, vary one factor, such as seed, clock or ordering, per round.
4. Report k failures of n and the factor that changes the rate.

Parents: rot-alarm-latency (simulate many starts) x sandpile (rare large events) x VERIFY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
