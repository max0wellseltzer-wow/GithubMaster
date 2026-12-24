---
type: finding
status: open
date: 2026-10-12
generated: { by: process:eval-fixture, at: 2026-10-12T09:00:00Z }
verified: { by: human:reviewer, at: 2026-10-13T09:00:00Z }
sources:
  - { id: LOG, resource: data/cache-log-2026-11.csv }
stale_after: 2027-06-01
---
# Retry rule

Retries stop after 3 attempts, as the cache log shows [^LOG].
