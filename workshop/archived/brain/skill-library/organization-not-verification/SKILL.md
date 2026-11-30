---
name: organization-not-verification
description: Separate agreement among a session's own files from evidence outside them. Use this whenever the support for a claim is another note, summary or table written by the same session.
---

# organization-not-verification

1. For each supporting file, check who produced it with `git log --format=%an,%s -- FILE`.
2. Mark supports written by the same session as INTERNAL.
3. Find one external route, such as a raw data file, a vendor page or an old backup.
4. Demote the claim to S2 if only INTERNAL support exists.

Parents: peer-verify (re-derive instead of trust) x backup-witness (an independent notary) x HONESTY

Status: Method only: not yet tested on this project.
