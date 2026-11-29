---
name: exec-certificate-field-audit
description: Lists the fields a tv-exec certificate asserts and checks each against where its value is stored. Use this whenever a certificate is shown as proof.
---

# exec-certificate-field-audit

1. List the asserted fields with `grep -n -i -E "def |assert|field|check|verify" tv-exec/exec/certificate.py`, which prints each field and check line.
2. For each asserted field, find the value's source in the chain or config.
3. Alter one value in a temporary copy and run the certificate check.
4. Report fields that stay green after the change.

Parents: gate-registry (armed only after proof) x self-attacking-referee (measure the judge on fake data) x HONESTY-organization-is-not-verification

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 2). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
