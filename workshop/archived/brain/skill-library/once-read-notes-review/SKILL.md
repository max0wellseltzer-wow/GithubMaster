---
name: once-read-notes-review
description: Lists the 24 keys that brain/note_reads.json shows were read once, with their size, so low-read notes are judged for what they protect before any pruning. Use this whenever you pick notes to archive from read counts.
---

# once-read-notes-review

1. Run `python -I -c "import json;d=json.load(open('C:/Autotrade/brain/note_reads.json'));print(sum(d.values()),len(d),[k for k,v in d.items() if v==1])"`. Today it gives 953 reads over 130 keys, 24 read once.
2. Compare with the top key, ideas/2026-10-29_token-cuts.md at 114 reads (12% of all reads).
3. For each once-read key that resolves, state in one line what that note holds that the most-read notes do not. If nothing, say so.
4. Output keep-on-record candidates. Read counts alone never justify removal.

Born from: birth-by-use. Lens: pilot. Parents: skill-maestro, note-reads-key-resolver.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 2). Not yet run on real work.
