---
type: finding
status: open
date: 2026-11-02
generated: { by: process:eval-fixture, at: 2026-11-02T09:00:00Z }
verified: { by: human:reviewer, at: 2026-11-03T09:00:00Z }
sources:
  - { id: LOG, resource: data/cache-log-2026-11.csv }
stale_after: 2027-06-01
---
# Cache hit rate

The hit rate was 61% over the first three days [^LOG].

**What would kill it:** a hit rate below 50% on the same log.
