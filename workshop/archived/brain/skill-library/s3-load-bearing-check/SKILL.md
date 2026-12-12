---
name: s3-load-bearing-check
description: Finds speculation used as support for firm claims. Use this whenever a note concludes something from claims marked S3.
---

# s3-load-bearing-check

1. Build a CLAIMS.json from the note's claims and their deps.
2. Run pk.py grade.
3. List flagged S3 support entries.
4. Downgrade each dependent claim in the report, not in the note.

Parents: dream-logic (new sentences from old) x source-labels (REAL, IMAGINED, FABRICATED) x GRADES S3 never load-bearing

Status: Method using protocol-kit's commands; not yet tested on this project.
