---
name: limits-vs-oldest-step
description: Lists nightly steps by first appearance and count beside each signed limit, showing which limits no logged step touches. Use this whenever a limit is cited as enforced.
---

# limits-vs-oldest-step

1. Run `awk -F'"' '{if(!($8 in f))f[$8]=$4; n[$8]++} END{for(s in n)print f[s],s,n[s]}' data/nightly/NIGHTLY_LOG.jsonl | sort`.
2. Run `grep -n '= "' tv-exec/limits.toml | cut -c1-90` to list each limit.
3. The oldest step may predate the 2026-10-21 signing. Ask what has lasted and whether any listed step could read a limit.
4. Run `grep -c '"dry_run": true' data/nightly/NIGHTLY_LOG.jsonl` and compare with the line count. Report unexercised limits.

Born from: promotion-tax. Lens: Lindy. Parents: nightly-step-homes, failed-step-day-trace.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
