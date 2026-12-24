---
name: read-seismo
kind: carry
does: Say what the record shows, without spin, and the one act that touches the goal next.
in: SEISMO.json
out: READING.md
skill: retro, source-labels
gate: works drift_seismograph reading
cost: 1
---
The record: {last}. The rest: {dir}/SEISMO.json.

Write {dir}/READING.md for the owner in ten lines or fewer: the goal, the share of commits that moved it, the longest run that did not and whether
that was `deliberate` (say what it bought) or `drift`, and when it happened. Only numbers the record holds. Last line:
`next: <one act on the outcome itself> | first: <command or file>`. Groundwork can be right; what matters is that someone chose it.
