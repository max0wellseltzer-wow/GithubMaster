---
name: checked-only-symbol-accounting
description: Partitions the 12,751 symbols in data/stocks/ACTIONS.jsonl into checked-only (4,043), dividend-bearing (7,350), split-bearing (3,365) and overlaps, so absence is told from not fetched. Use this whenever you read missing actions as none.
---

# checked-only-symbol-accounting

1. Read data/stocks/ACTIONS.jsonl by symbol and kind; a "checked" row has date "" and value 0.0.
2. Run `grep -o '"symbol": "[^"]*", "yahoo": "[^"]*", "kind": "[^"]*"' data/stocks/ACTIONS.jsonl | awk -F'"' '{s=$4;k=$12;if(k=="checked")C[s]=1;else if(k=="dividend")D[s]=1;else if(k=="split")S[s]=1} END{for(s in C)u[s];for(s in D)u[s];for(s in S)u[s];for(s in u)n[(C[s]?"C":"")(D[s]?"D":"")(S[s]?"S":"")]++;for(x in n)print n[x],x}'` to print symbols per kind-set (C checked, D dividend, S split).
3. Find the fetcher's universe file with `grep -rl ACTIONS.jsonl --include=*.py .` and list its symbols with no row.
4. Report the partition and that count.

Born from: mechanism-card. Lens: pilot. Parents: scope-creep-check, intent-sorter.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
