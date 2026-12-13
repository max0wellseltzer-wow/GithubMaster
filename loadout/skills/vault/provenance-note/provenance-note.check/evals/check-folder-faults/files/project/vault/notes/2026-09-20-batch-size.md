---
type: finding
status: open
date: 2026-09-20
generated: { by: process:eval-fixture, at: 2026-09-20T09:00:00Z }
verified: { by: human:reviewer, at: 2026-09-21T09:00:00Z }
sources:
  - { id: K9, resource: notes/old-survey.md }
stale_after: 2027-06-01
---
# Batch size

Batches of 500 rows give the best throughput.

**What would kill it:** throughput at 500 rows below throughput at 250 rows on the same machine.
