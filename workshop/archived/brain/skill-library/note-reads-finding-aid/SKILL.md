---
name: note-reads-finding-aid
description: Builds a finding aid for brain/note_reads.json and says where it is only an analogy. Use this whenever you need what is here and what is missing.
---

# note-reads-finding-aid

1. Run `python -c "import json;d=json.load(open('brain/note_reads.json',encoding='utf-8'));print(type(d).__name__,len(d),list(d)[:3])"` for scope.
2. Run `git log --format=%h -- brain/note_reads.json | wc -l` for provenance.
3. Sort each finding: in our power (what the file records) or not (what readers did unlogged).
4. If the file has no provenance or missing-items field, say the aid is an analogy. Report only.

Born from: mechanism. Lens: Stoic dichotomy of control. Parents: note-reads-key-resolver, once-read-notes-review.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
