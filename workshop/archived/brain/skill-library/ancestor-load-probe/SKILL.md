---
name: ancestor-load-probe
description: Checks that a large source file actually loaded in a fresh session instead of being silently cut. Use this whenever a big ancestor file is part of a loadout and answers look as if it was missed.
---

# ancestor-load-probe

1. Choose five probe facts spread through the file, at the start, quarter marks and end, using Grep for exact lines.
2. Ask a fresh chat only the probe questions with the file loaded the normal way.
3. Mark each answer FOUND or MISSED and print the byte offset of each probe.
4. If the misses cluster past one offset, report that offset as the load limit for this route.

Parents: prove-the-read (hash chunks with a gist) x clone-check (fingerprint a copy against its source) x LOADOUT

Status: Method only: not yet tested on this project.
