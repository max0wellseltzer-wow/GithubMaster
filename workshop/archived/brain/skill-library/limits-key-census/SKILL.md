---
name: limits-key-census
description: Use this whenever you need to know which keys in tv-exec/limits.toml are still named in claude_components/memory/MEMORY.md and which appear nowhere, counted per key. It only reports.
---

# limits-key-census

1. Run `awk 'NR==FNR{if($0~/^[a-z_]+ *=/){split($0,a,/[ =]/);k[a[1]]=1};next}{for(x in k)if(index($0,x))c[x]++}END{for(x in k)print x,c[x]+0}' tv-exec/limits.toml claude_components/memory/MEMORY.md | sort -k2 -n` to list each limit key with the count of memory lines naming it.
2. Keys with 0 are the uncounted rows. Keys above 0 survived into memory. Report both totals against the key count.
3. Run `grep -c '^- \[' claude_components/memory/MEMORY.md` and compare it with the 70 line total so index lines are not mistaken for entries.

Born from: evo. Lens: Samkhya. Parents: keys-in-process, colosseum-wins-vs-signed-limits.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
