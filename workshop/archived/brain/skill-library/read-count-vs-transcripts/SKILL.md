---
name: read-count-vs-transcripts
description: Check a few note_reads.json counts against real Read calls found in session transcripts. Use this whenever the counts are used as evidence of what Claude actually opened.
---

# read-count-vs-transcripts

1. Print the highest and lowest counts with `grep -E ': [0-9]+,?$' brain/note_reads.json | sort -t: -k2 -nr | sed -n '1p;$p'`, then pick one more low key from the file.
2. Use transcript-grep on each key's file name for Read tool inputs and count hits.
3. Compare the counts and note the transcript date range covered.
4. Report agreement, gap or CANT-TELL; do not tune the file to match.

Born from: round-one. Lens: pilot. Parents: practice-drift, plugin-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
