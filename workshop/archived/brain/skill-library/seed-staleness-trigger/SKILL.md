---
name: seed-staleness-trigger
description: Sets a dormant check that goes red when the full protocol changes but its seed does not. Use this whenever a seed is kept beside a long protocol that may later change.
---

# seed-staleness-trigger

1. Record the full edition's hash beside the seed's header.
2. Write a check that recomputes the hash and compares.
3. Show the check passing now and failing on a changed copy in the scratch folder.
4. Say whether it is wired anywhere; if not, mark it BUILT only.

Parents: built-not-wired (BUILT, INSTALLED, RAN with proof) x lysogen-guard (dormant check with a trigger) x LOADOUT

Status: Method only: not yet tested on this project.
