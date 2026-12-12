---
name: read-share-concentration
description: Measure how much of all note reads fall on the top few keys and whether new kinds of keys still appear. Use this whenever a few notes are said to carry the memory.
---

# read-share-concentration

1. Run `grep -o '"[^"]*": *[0-9]*' brain/note_reads.json | awk -F'": *' '{print $2,$1}' | sort -rn | awk '{t+=$1;c[NR]=$1;x=log(NR);y=log($1);sx+=x;sy+=y;sxx+=x*x;sxy+=x*y} END{for(i=1;i<=3;i++)a+=c[i];for(i=1;i<=10;i++)b+=c[i];print "top3",a/t,"top10",b/t,"slope",(NR*sxy-sx*sy)/(NR*sxx-sx*sx)}'` to print both shares.
2. Read the log-log slope from that line as the exponent.
3. Note that CLAUDE.md and CONTEXT.md reads may be loader-forced, inflating them.
4. Report as S2, decided by a per-session read log.

Born from: round-one. Lens: pilot. Parents: heaps-saturation, recency-bias-in-memory.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
