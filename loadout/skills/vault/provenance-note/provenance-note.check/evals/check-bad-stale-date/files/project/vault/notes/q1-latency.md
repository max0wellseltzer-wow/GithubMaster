---
type: finding
status: open
date: 2026-11-18
generated: { by: process:eval-fixture, at: 2026-11-18T08:30:00Z }
verified: { by: human:reviewer, at: 2026-11-19T08:30:00Z }
sources:
  - { id: LOG, resource: data/latency-q1.csv }
stale_after: end of Q1 2027
---
# Q1 latency

The p95 latency of the export job fell from 1.8 s to 1.1 s after the index change [^LOG].

**What would kill it:** a p95 above 1.5 s on the same job for a week.
