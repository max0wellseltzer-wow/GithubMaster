---
name: clinic-fix
description: Work through ghm clinic findings one at a time - fix with the finding's needle, then re-run only that clinician (--only) until it is clear. Use when the clinic or doctor reports findings.
---

# clinic-fix

`G` = `ghm` or `python -B {{GHM}}/loadout/ghmGHM.py`.

1. `$G clinic <repo>` - each finding reads `<point>  <what>  needle: <command>`.
2. Take ONE finding. Irreversible needle (delete, reset, prune)? Ask first. Else run the needle.
3. `$G clinic <repo> --only <that clinician>` - must print `clear` for it. Not clear: one more try, then `dead:`.
4. Next finding. End with `$G clinic <repo>` → `CLINIC CLEAR`, and `$G doctor <repo>`.
Report `finding | needle run | re-check line` per finding.
