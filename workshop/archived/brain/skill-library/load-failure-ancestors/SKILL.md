---
name: load-failure-ancestors
description: Checks that every memory file named to load is loadable. Use this whenever a session fails to load a large ancestor file.
---

# load-failure-ancestors

1. List the files in the load list with sizes.
2. Try to Read each with limits.
3. Record the ones that fail.
4. Suggest slices.

Parents: access-check (what is reachable) x write-only-log (written but never read) x LOADOUT largest ancestors failed to load

Status: Method only: not yet tested on this project.
