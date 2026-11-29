---
name: sleep-sampled-reread
description: Pick three random lines from brain/_sleep/settled.tsv and re-derive their reasoning from the files they cite. Use this whenever Max asks if the settled list can be trusted.
---

# sleep-sampled-reread

1. Choose three rows with a seeded random draw and print the seed.
2. For each, grep DECISIONS.md and brain/_decisions.md for the quoted wording in the note column.
3. Label each row RAN when the grep finds the source, READ when only one file mentions it, RECALLED when nothing is found, and report the counts.

Parents: claim-status-labels (RAN, READ, RECALLED) x numbers-pass (every number traced) x HONESTY name the decider and run it

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
