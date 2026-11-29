---
name: seed-lost-sentence-report
description: Reports which sentences of a protocol a seed dropped and which of those leave the reader unable to act. Use this whenever the cut text must still be executable.
---

# seed-lost-sentence-report

1. Diff the seed against the source by sentences.
2. Run amnesia on the seed alone and list dangling references.
3. For each dangling reference, find the dropped source sentence that defined it.
4. Restore the shortest definition, or mark the seed insufficient.

Parents: amnesia (flag unresolved back-references) x tip-of-tongue (vague placeholders and what they leave unnamed) x LOADOUT

Status: Method only: not yet tested on this project.
