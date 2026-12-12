---
name: false-accusation-guard
description: Checks an accusation that a past session dropped, ignored or contradicted something against the files before it is posted. Use this whenever a handoff or mailbox post blames another session.
---

# false-accusation-guard

1. Quote the accusing sentence and name the accused session and artifact.
2. Grep brain/handoffs and the transcript digests for the accused item under its other names.
3. Search git log for a commit touching the item.
4. If anything is found, rewrite the accusation as a question; otherwise post it with the queries listed.

Parents: mimicry-trust-guard (borrowed-authority sentences) x green-after-red (resolution never posted) x P2 false accusation costs more

Status: Method only: not yet tested on this project.
