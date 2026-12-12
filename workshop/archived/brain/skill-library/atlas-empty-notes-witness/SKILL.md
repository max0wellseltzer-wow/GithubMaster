---
name: atlas-empty-notes-witness
description: Explains why the atlas notes file is empty by checking its history and neighbours. Use this whenever brain/atlas/notes.jsonl is read as meaning no notes exist.
---

# atlas-empty-notes-witness

1. Run `wc -c brain/atlas/notes.jsonl; ls brain/atlas; git log --oneline -- brain/atlas/notes.jsonl | wc -l`.
2. Zero bytes can mean never written, wiped, or a writer that never ran. Pick one from the commit count.
3. State who this emptiness is true for. The reader expecting notes and the writer never started disagree.
4. Report only.

Born from: birth-by-use. Lens: Zhuangzi perspectivism. Parents: atlas-db-sync-direction, confabulation-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
