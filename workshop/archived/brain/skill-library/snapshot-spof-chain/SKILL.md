---
name: snapshot-spof-chain
description: Name the single shared assumption behind brain/snapshot.ps1 and its backup targets and stress it. Use this whenever Max asks whether the brain backup would survive a failure.
---

# snapshot-spof-chain

1. Read brain/snapshot.ps1 and list what it copies, to where, and with which account.
2. Write the one assumption all copies share, such as the same disk, repo or credential.
3. Stress it by listing one failure that kills every copy at once, and check how git or origin covers it.

Parents: access-check (what can be reached) x immune-memory-placeholder x P3 single point of failure

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
