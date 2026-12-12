---
name: meta-streak-alarm
description: Raises an alarm after three META turns in a row and forces a conscious choice. Use this whenever tagging turns shows the session talking about its tooling.
---

# meta-streak-alarm

1. Feed tags to pk.py tag, which prints the alarm at the third META in a row.
2. On alarm, write two options in the log: return to the object, or continue on purpose with a reason.
3. Never redirect silently. Record the choice with the tag that follows.
4. Reset the streak only when an OBJECT turn appears.

Parents: apoptosis (act only on a sustained run, a recovery resets) x lysogen-guard (dormant check that fires on a trigger) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
