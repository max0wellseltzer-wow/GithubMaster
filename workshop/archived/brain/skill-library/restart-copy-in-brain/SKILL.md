---
name: restart-copy-in-brain
description: Compare brain/_me/RESTART-newest.md with the newest plans/RESTART file. Use this whenever the two copies may have split.
---

# restart-copy-in-brain

1. Run `python -I -c "import hashlib,glob;n=sorted(glob.glob('plans/RESTART*'))[-1];h=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest();print(n,h(n)==h('brain/_me/RESTART-newest.md'))"` to compare the two copies by hash.
2. If it prints False, run `git log -1 --format="%h %cI" -- brain/_me/RESTART-newest.md` and the same for the plans file to see which is later.
3. Report which copy sessions load, and ask Max whether one should be removed.

Parents: db-replication-ledger (copies of one truth) x chain-fork-guard (both sides changed) x P3 single point of failure

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
