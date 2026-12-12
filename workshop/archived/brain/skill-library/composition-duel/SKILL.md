---
name: composition-duel
description: Pits a composed loadout against each uncombined ancestor on the same tasks with graders blind to which is which. Use this whenever a merged prompt or skill set is claimed better than its parts.
---

# composition-duel

1. Name the composition and its ancestors. Write one shared task list before any run.
2. Run each arm on the tasks in fresh chats and strip names from the outputs, shuffling order.
3. Give pairs to a grader from another model family. Record wins with `python ../protocol-kit/scripts/pk.py calib RESULTS.csv`.
4. Call the composition a hypothesis unless it beats every ancestor.

Parents: reassort (compose variants from parts) x swiss-pairing (cheap pairing of many candidates) x LOADOUT

Status: Method using protocol-kit's commands; not yet tested on this project.
