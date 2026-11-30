---
name: mailbox-post-secret-header-test
description: Run the pre-post checks on a draft for issue 41 using fake secrets and a bad header to see if the checker catches them. Use this whenever Max asks if the mailbox gate works.
---

# mailbox-post-secret-header-test

1. Write three drafts in the scratchpad, one with a fake key string, one with an e-mail address and one with no FROM line.
2. Run the check step of mailbox-post on each and capture results.
3. Print caught or missed per draft, using only fake values.

Parents: mailbox-post (safe posting checks) x plant-ledger (planted failures) x S3 push to the break and study it

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
