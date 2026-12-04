---
type: finding
status: open
date: 2026-09-20
generated: { by: process:eval-fixture, at: 2026-09-20T09:00:00Z }
verified: { by: human:reviewer, at: 2026-09-21T09:00:00Z }
sources:
  - { id: LOG, resource: data/cache-log-2026-11.csv }
stale_after: 2027-06-01
---
# Batch size

Batches of 500 rows give the best throughput [^LOG].
