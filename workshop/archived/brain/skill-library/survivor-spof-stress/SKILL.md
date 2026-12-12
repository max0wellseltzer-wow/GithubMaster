---
name: survivor-spof-stress
description: Finds the one assumption shared by every surviving strategy and stresses it numerically. Use this whenever several strategies survived testing and someone treats them as independent evidence.
---

# survivor-spof-stress

1. List each survivor's assumptions in CLAIMS.json, then run `python ../protocol-kit/scripts/pk.py spof CLAIMS.json`.
2. Pick the assumption shared by all, such as one data vendor, one regime or one cost model.
3. Perturb it numerically and rerun each survivor, printing the shift.
4. Cite whether the literature has measured that assumption.

Parents: regime-split (condition on the shared world) x influence-lens (find what a result stands on) x P3

Status: Method using protocol-kit's commands; not yet tested on this project.
