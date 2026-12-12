---
name: complexity-claim-timing
description: Test a claimed running time by measuring scaling on growing inputs. Use this whenever an algorithm is claimed to run in a given order.
---

# complexity-claim-timing

1. Time the routine for n, 2n, 4n and 8n with a dark frame subtracted.
2. Fit the log-log slope.
3. Compare with the claimed exponent.
4. Report the slope and the range timed.

Parents: dark-frame (empty-call control) x half-life (doubling arithmetic) x VERIFY cheapest falsifier first

Status: Method only: not yet tested on this project.
