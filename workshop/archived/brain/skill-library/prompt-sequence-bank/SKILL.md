---
name: prompt-sequence-bank
description: Keeps a bank of prompt and outcome sequences for outside lookup and replay. Use this whenever prompt tests are repeated and past runs are lost.
---

# prompt-sequence-bank

1. Store each prompt and reply by hash with the date and arm name.
2. Record the case id and grader verdict beside it.
3. Query the bank before a new run to see if the same pair exists.
4. Replay a stored run to check the stored verdict still holds.

Parents: replay-recorder (record and replay) x content-store (sha256 storage) x STEERING

Status: Method only: not yet tested on this project.
