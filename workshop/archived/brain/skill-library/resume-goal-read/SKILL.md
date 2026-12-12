---
name: resume-goal-read
description: Reads the last user message literally against the pinned goal on a resume and lists any ask the goal does not cover. Use this whenever a session resumes and the new message looks like a different job.
---

# resume-goal-read

1. Find the session through session-roster and open its log head, for example `ls brain/handoffs | sort | tail -n 1` and then head on that file.
2. List each explicit constraint in the newest message.
3. Mark each as covered by the pinned goal, new, or conflicting.
4. For new or conflicting ones, ask Max whether to re-pin the goal.

Parents: read-as-spec (binding constraints) x session-roster (which session is which) x DRIFT

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
