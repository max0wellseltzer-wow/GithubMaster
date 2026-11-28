---
name: capsule-vs-card-text
description: Compare a file in plans/capsules with the matching card in plans/PLAN.md. Use this whenever Max asks if a capsule still tells the truth about its card.
---

# capsule-vs-card-text

1. List the capsules: `ls plans/capsules`. Use GT04_GT03.md unless the user names another.
2. Find where its cards sit: `grep -oE 'GT[0-9]+' plans/capsules/GT04_GT03.md | sort -u | while read -r g; do grep -n "$g" plans/PLAN_TOC.md; done`. Read those slices of PLAN.md.
3. Print capsule lines missing from the plan: `grep -vxFf plans/PLAN.md plans/capsules/GT04_GT03.md`. For the reverse, swap the two files and keep only lines inside the card slice.

Parents: card-truth-check (card against today) x file-digest-cards-placeholder x S4 cheap decider first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
