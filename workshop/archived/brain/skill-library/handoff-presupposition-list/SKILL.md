---
name: handoff-presupposition-list
description: Lists what a handoff assumes the next session already knows. Use this whenever a handoff in brain/handoffs will be read by a fresh session or a cloud peer.
---

# handoff-presupposition-list

1. Read the handoff as a reader with only the files CLAUDE.md names.
2. List every undefined acronym, id, nickname and file, starting with `grep -ohE "\b[A-Z]{2,}[0-9]*\b" brain/handoffs/2026-10-30_1454_17489ff3.md | sort | uniq -c | sort -rn | head -n 20`.
3. Grep to see which are defined in the load files.
4. Propose the minimum extra files to load or the sentences to add.

Parents: view-from-zero (definite first mentions) x over-the-shoulder (undefined ids and acronyms) x LOADOUT smallest file set

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
