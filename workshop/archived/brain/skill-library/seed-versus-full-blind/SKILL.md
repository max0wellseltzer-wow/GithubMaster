---
name: seed-versus-full-blind
description: Tests a spark seed against its full edition on the same tasks with graders blind to which is which. Use this whenever a seed claims to carry a full protocol.
---

# seed-versus-full-blind

1. Write ten tasks that depend on the protocol's gates.
2. Run the seed and the full text in fresh chats on each task.
3. Strip labels and give outputs to a grader from another family for HONORED, LAPSED or CANT-TELL.
4. Report both rates with the overlap, and the task count.

Parents: cold-replication (run from the recipe, blind to numbers) x clone-check (compare outputs over probes) x BLIND CALIBRATION

Status: Method only: not yet tested on this project.
