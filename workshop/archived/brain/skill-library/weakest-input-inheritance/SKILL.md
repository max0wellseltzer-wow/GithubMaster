---
name: weakest-input-inheritance
description: Compute the grade of a derived claim from its inputs and show where it drops. Use this whenever a conclusion rests on several earlier results.
---

# weakest-input-inheritance

1. List the inputs of the conclusion with their grades in CLAIMS.json deps.
2. Run `pk.py grade CLAIMS.json` and `pk.py spof CLAIMS.json`.
3. Read which input sets the effective grade.
4. Put the check for that input first in the work queue, since it caps everything above it.

Parents: reliability-engineer (a chain fails at its weakest element) x instrumentation-engineer (error budget by input) x GRADES

Status: Method using protocol-kit's commands; not yet tested on this project.
