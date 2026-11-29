---
name: referee-packet-builder
description: Build a hostile-referee packet containing scripts and claims but no answer key or authoring prose. Use this whenever a result is ready for a different AI to attack.
---

# referee-packet-builder

1. Write CLAIMS.txt with one claim per line using the source's definitions.
2. Run `python ../protocol-kit/scripts/pk.py refpack OUTDIR CLAIMS.txt FILE...`.
3. Check the folder has no files that name expected answers.
4. Add one planted false claim to test the referee and keep it out of the packet notes.

Parents: escape-proof (Windows path handling when copying) x heredoc-promoter (scripted repeated chores) x REFEREE no answer key

Status: Method using protocol-kit's commands; not yet tested on this project.
