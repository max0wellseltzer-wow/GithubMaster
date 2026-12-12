---
name: archive-before-delete
description: Checks that a transcript or note proposed for deletion has an archive. Use this whenever cleanup of brain folders is suggested.
---

# archive-before-delete

1. List the targets and compare with what Max approved.
2. Check each exists in brain/_archive.
3. Compare sha256 with the archived copy.
4. Block any without a verified archive and report it.

Parents: consent-scope (approval against exact targets) x archive-without-bloat (measure bytes) x LOADOUT project state apart

Status: Method only: not yet tested on this project.
