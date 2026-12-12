---
name: refpack-handoff
description: Build a referee packet that carries scripts and claims but no prose or keys. Use this whenever a result is going to a hostile reader.
---

# refpack-handoff

1. Write claims one per line in CLAIMS.txt.
2. Run `python ../protocol-kit/scripts/pk.py refpack OUTDIR CLAIMS.txt FILE...`.
3. Check the output folder for skipped files and confirm no `.md` summaries or keys came across.
4. Add nothing by hand to the folder before it is sent.

Parents: staged-secret-scan (scan what leaves) x key-hit-triage (real versus fixture) x REFEREE

Status: Method using protocol-kit's commands; not yet tested on this project.
