---
name: crucible-note-reads-vs-progress
description: Runs the crucible on one real line from brain/note_reads.json and one from tv-forge/progress.txt, grading each S0 to S3. Use this whenever a claim about what was read or what the conductor can do needs a check that could fail it.
---

# crucible-note-reads-vs-progress

1. Quote claim A from `sed -n '2p' brain/note_reads.json` and claim B from `grep -n "lawful route" tv-forge/progress.txt | cut -c1-200`.
2. Check B with `grep -n "D165" tv-forge/progress.txt | cut -c1-120`; a later line withdrawing it discards B. Check A with `git log --format=%ad --date=short -- brain/note_reads.json | head -3`; no recent date restricts A.
3. Grade S0 no support, S1 one source, S2 two independent, S3 reproduced. Keep, restrict or discard by grade.
4. A null result is a full success. Name one change to how we check that this run suggests.

Born from: crucible. Lens: Promptbreeder. Parents: once-read-notes-review, note-reads-key-resolver.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
