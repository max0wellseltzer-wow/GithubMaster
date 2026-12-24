# Service memory

L0: Upload service settings and the rules that changed them.

L1 current values
[upload.retry] 3 retries before the job fails
[upload.retry] 5 retries before the job fails
[upload.timeout] 30 seconds per request
[db.pool] 10 connections; was 6 until 2026-11-02 because the reports ran out of connections
[sync.window] the sync runs next week, after the freeze

index: rollback

L2 sections
[rollback] The rollback window is 48 hours after a deploy. Source: runbook section 4.
