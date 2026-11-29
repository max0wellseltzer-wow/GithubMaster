---
name: atlas-db-sync-direction
description: Read brain/atlas/db_sync.py and state which side wins when notes.jsonl and the database disagree. Use this whenever Max asks if an atlas edit could be overwritten.
---

# atlas-db-sync-direction

1. List the write calls with line numbers: `grep -n -i -E 'insert|replace|delete|truncate|drop' brain/atlas/db_sync.py`.
2. Read around those lines and write one sentence on which side wins, and what happens to a row present on only one side.
3. Mark the sentence READ, since nothing was executed. A RAN version would copy notes.jsonl and the database to a temp folder, edit one row on each side, run the sync there, and compare.

Parents: db-replication-ledger (primary and replica by version) x chain-fork-guard (records both sides edited) x P3 single point of failure

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
