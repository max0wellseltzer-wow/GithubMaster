---
name: payback-claim-ids
description: Gives each measured claim in the 2026-11-01 payback audit a parent-derived ID with a prior and a likelihood ratio. Use this whenever a cost or fires figure from the audit is cited.
---

# payback-claim-ids

1. Run `grep -n -E "[0-9]+ fires" brain/ideas/2026-11-01_payback-audit.md | head -20` to list the measured claims.
2. Give each an ID built from its parent, such as PA-20261101-03, with children PA-20261101-03.1.
3. Write the prior held before the measurement, then how many times likelier the logged number is if the claim holds than if it does not.
4. Report only and leave the audit untouched.

Born from: register. Lens: Bayes. Parents: token-claim-measured-ratio, hook-cost-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
