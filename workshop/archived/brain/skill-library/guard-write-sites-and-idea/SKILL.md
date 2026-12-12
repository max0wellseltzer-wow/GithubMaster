---
name: guard-write-sites-and-idea
description: Use this whenever the real-brains note is cited for a write guard. It lists where own_writes.py takes outside input or writes, so the party forced to act is read from code and not from the note.
---

# guard-write-sites-and-idea

1. Run `grep -nE 'sys\.argv|open\(|\.write\(' skill-library/own-writes-guard/own_writes.py` from the repository root.
2. Run `grep -niE 'guard|write' brain/ideas/2026-11-05_real-brains.md | head -20` to see what the note claims.
3. If step 1 is empty, writes happen under other names, so read the chokepoint by hand before trusting either file.

Born from: market-fire. Parents: mise-en-place, own-writes-guard.

Status: Read and kept by a living Claude (useful 2, fascinating 1): reads the write chokepoint from code, not the note; says what an empty grep means. Commands checked, status PASS. Not yet shown to help on a real task.
