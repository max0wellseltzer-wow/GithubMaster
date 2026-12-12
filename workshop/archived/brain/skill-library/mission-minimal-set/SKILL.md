---
name: mission-minimal-set
description: Finds the smallest set of context files that still lets a stated mission succeed. Use this whenever a session loads many files and the mission fits in a few.
---

# mission-minimal-set

1. Write the mission in one sentence and list its needs as short phrases.
2. Map each need to the file that supplies it, using Grep on the named subfolder.
3. Files supplying no need go to a removable list. Run pk.py loadout on the remaining set.
4. Mark the result a hypothesis until a fresh run with the small set matches the full set.

Parents: ablation-ladder (remove one rung, keep if goal reachable) x skill-finder (match needs to files) x LOADOUT

Status: Method using protocol-kit's commands; not yet tested on this project.
