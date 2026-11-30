---
name: memory-single-point-failure
description: Finds the one file, tool or habit that the project's memory depends on entirely. Use this whenever Max asks what loses everything if it breaks.
---

# memory-single-point-failure

1. List where state lives, from brain/CONTEXT.md, brain/_decisions.md, brain/handoffs and DECISIONS.md.
2. For each, count the copies and the last snapshot, using brain/snapshot.ps1 output.
3. Name the one thing every recovery path needs, such as an index or one machine.
4. Stress it by moving the file in a scratch copy and report what breaks.

Parents: caste-split (one writer many readers) x db-replication-ledger (copies compared key by key) x P3 single point of failure

Status: Method only: not yet tested on this project.
