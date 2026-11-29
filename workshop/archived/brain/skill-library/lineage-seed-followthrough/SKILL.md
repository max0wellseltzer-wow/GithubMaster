---
name: lineage-seed-followthrough
description: Measures what happened to each parent idea file named in brain/_lineage.md after the entry date, answering whether pulse.ps1 seeds led to later work. Use this whenever a lineage entry is read as proof an idea was used.
---

# lineage-seed-followthrough

1. List the ideas/ files named in C:/Autotrade/brain/_lineage.md (token-economy-from-videos, slop-protocols-for-the-brain, consolidating-memory, how-ideas-reproduce).
2. For each, count commits after the entry date: `git -C C:/Autotrade log --since=<date> --oneline -- brain/ideas/<file> | wc -l`, and notes citing it: `grep -rl -F "<file>" C:/Autotrade/brain --include=*.md | wc -l`.
3. Print file, commits after, citing notes. A zero in both marks a seed that was named but not followed.

Born from: empty-regions. Lens: pilot. Parents: brain-tools-ps1-parse, lane-resurrection.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.
