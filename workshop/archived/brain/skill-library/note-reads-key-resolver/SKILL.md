---
name: note-reads-key-resolver
description: Tests how many reads in brain/note_reads.json can be attributed to one real file and which keys are only the text of a search pattern. Use this whenever you quote a read count as evidence a note was used.
---

# note-reads-key-resolver

1. Test all 130 keys against brain/ and the repo root with `python -I -c "import json,os;d=json.load(open('brain/note_reads.json'));m=[k for k in d if not(os.path.exists('brain/'+k) or os.path.exists(k))];print(len(d),sum(v for v in d.values() if isinstance(v,int)),len(m),m)"`, which prints key count, total reads, unresolved count and the unresolved keys.
2. Class the unresolved keys as glob (14), list (3) or dead; count the eleven dead ones again.
3. Sum reads by class. The exact-file share of the 953 reads is the real fact.
4. A key is what a tool was asked, not what it found.

Born from: mechanism-card. Lens: pilot. Parents: skill-maestro, file-digest-cards.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 3). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
