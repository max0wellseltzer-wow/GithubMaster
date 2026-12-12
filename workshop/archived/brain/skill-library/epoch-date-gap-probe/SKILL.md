---
name: epoch-date-gap-probe
description: Probe date code with dates before and after an epoch, at zones and at month ends. Use this whenever code converts timestamps to dates or back.
---

# epoch-date-gap-probe

1. Write a table of dates including 1970-01-01, a leap day, a month end and a timezone shift.
2. Run the function on each and print result.
3. Compare with an independent library call.
4. Record any difference as a bug claim with the failing input.

Parents: time-semantics-contract (what each time field means) x probe-kit (edge inputs) x VERIFY

Status: Method only: not yet tested on this project.
