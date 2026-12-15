---
type: finding
status: open
date: 2026-10-05
generated: { by: process:eval-fixture, at: 2026-10-05T09:00:00Z }
verified: { by: human:reviewer, at: 2026-10-06T09:00:00Z }
sources:
  - { id: LOG, resource: data/cache-log-2026-11.csv }
stale_after: 2027-06-01
---
# Latency budget

The budget holds at 200 ms on the cache path [^LOG].

**What would kill it:** p95 above 200 ms on 3 days in a row.
