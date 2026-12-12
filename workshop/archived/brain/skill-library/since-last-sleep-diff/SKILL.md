---
name: since-last-sleep-diff
description: Diffs the file list in brain/_sleep/manifest.tsv against what is on disk now, to show what the brain gained or lost since the last sleep. Use this whenever you need to know what sleep never saw.
---

# since-last-sleep-diff

1. Last sleep in roots.tsv is 2026-10-27 17:37, root 0db25796b238, 279 files. Count the days since with `python -c "import datetime; print((datetime.date.today()-datetime.date(2026,10,27)).days)"`.
2. List the files the manifest never saw, counted per folder, with `awk -F'\t' 'NR==FNR{if($0!~/^#/)m[$1]=1;next} !($0 in m)' brain/_sleep/manifest.tsv <(find brain -type f -not -path 'brain/_archive/*' | sort) | cut -d/ -f1-2 | sort | uniq -c`.
3. Swap the two inputs for removed files, and compare the bytes column for changed ones.
4. Report the days with the counts.

Born from: negative-space. Lens: pilot. Parents: mailbox-read, sleep-sampled-reread.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
