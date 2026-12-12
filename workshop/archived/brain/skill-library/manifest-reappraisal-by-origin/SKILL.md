---
name: manifest-reappraisal-by-origin
description: Groups the byte-identical rows of brain/_sleep/manifest.tsv by origin folder and names which copy to keep and which are archive copies. Use this whenever the manifest looks bigger than the memory it describes.
---

# manifest-reappraisal-by-origin

1. Count shared hashes with `cut -f3 C:/Autotrade/brain/_sleep/manifest.tsv | sort | uniq -c | awk '$1>1' | wc -l`. It gives 69 groups covering 204 of 279 rows, only 144 distinct files.
2. For each group, split rows by first path segment (`~` 159 rows, claude_components 73, brain 17). Respect des fonds says keep copies by origin, so a copy in memory-archive-2026-10-24 is an archive and a copy in claude_components/memory is the working one.
3. Output group, bytes, working copy, archive copies. The largest group is autotrade-strategy-state.md at 13,272 bytes, three times. Delete nothing.

Born from: mechanism-card. Lens: pilot. Parents: archive-without-bloat, gray-goo-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
