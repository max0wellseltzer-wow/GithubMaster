---
name: bus-runbook-by-age
description: Builds a runbook for tools/bus.py that orders commands by how long they have survived. Use this whenever someone must operate the bus and no note mentions it.
---

# bus-runbook-by-age

1. Run `grep -nE "^def |^class |add_argument|argv" tools/bus.py` to list every entry point with its line number.
2. Date each entry point with git log on tools/bus.py, oldest first. The longest-lived ones lead the runbook.
3. For each, write the call, the input it expects and what it prints, as read from the code.
4. Mark anything not readable from the code as unknown. Do not edit tools/bus.py.

Born from: empty-job. Lens: Lindy. Parents: novice-operator, hapax-commands.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
